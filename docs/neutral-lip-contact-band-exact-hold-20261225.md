# Neutral continuous lip-contact band: exact fixed-perimeter impossibility (HOLD)

2026-12-25. Independent source-only research, main
`b33712c8facedd6fec6c865a086f899a95612d4a` untouched. No candidate
mesh, rendered candidate, pose, material, or new production change.
The single proposed local family fails its necessary conditions;
there is no reason to relax the conditions to generate an apparent pass.

## Anatomical boundary and one experiment

Primary reference findings, accessed 2026-12-25:

- [Groleau et al. 2007, original biomechanical face model](https://www.isca-archive.org/maveba_2007/groleau07_maveba.html)
  simulates facial muscles and models both lip/lip and lip/teeth contacts
  as separate constraints. This supports the need for actual contact,
  not the specific proposed vertical-only displacement.
- [Physical properties of human lips, PMID 7161288](https://pubmed.ncbi.nlm.nih.gov/7161288/)
  reports experimental force-displacement measurements at four contact
  areas. It describes near-linear small displacements below 1 mm and
  different upper/lower stiffness. A 1-mm unilateral displacement cap is
  **ours**, a conservative necessary-condition scope, not the study's
  universal geometric tolerance or a prescribed tissue stiffness.
- [Lip and jaw kinematics during bilabial stops, 1997](https://pubs.asha.org/doi/10.1044/jslhr.4004.877)
  reports lip compression and interaction with jaw kinematics during
  speech. It does not authorize mesh interpenetration or a forced closed
  pose in every resting human. [Saxena et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34188407/)
  histological transitions at the commissure and the previous
  [neutral surface diagnosis](https://github.com/proofgauge/morphstage/tree/cd5d230dfc91fa766d31defc4158e04ea557b00b)
  reinforce that a surface-only GNM mesh cannot identify clinical tissue
  volumes or force response.

No human photo, donor shape, measured strength, or code copied. The
test holds all teeth, jaw, eye, other face and body coordinates fixed.
The actual official BODY template is used, not a HEAD vertex-ID map.
On each official literal lip patch, 35 exterior perimeter vertices
are fixed; only its 81 interior + 29 lip/socket-bridge vertices may
move, for 220 total. All X/Z coordinates are held fixed. Changes in Y
alone are a small surface proxy, not a biological tissue FEM.

The prior strict 143 finite crossings yield three connected
intersection-segment components (endpoint matching 10 nm solely for
observational connectivity; never used as a collision exemption).
The main transverse component has 137 segments, 138 nodes, degree 2
except two degree-1 ends. It spans 45.78272 mm, versus 48.78148 mm for
the literal lips. It is an existing mesh trace, **not** a verified
clinical seal at the termini. Preserve this one actual connected trace
as a putative contact band, rather than deleting crossings by simply
separating the lips or creating an artificial slit.

## Finite affine constraints and exact contradiction

Official raw SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
body.bin `5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`;
body.json `f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b`.
Raw and exported lip coordinates byte-identical. Exact 37,105-vertex
74,000-face source topology and prior strict / sensitivity predicates
checked. Prior diagnosis script blob `7e5d2cd0b2df861e234bf0c8b541aee76efe389b`.
Run `tools/diagnose_neutral_contact_band.py --weights <authorized-NPZ>
--asset-dir <verified-export> --pair-source <pinned-prior-predicate>
--oral-probe <pinned-prior-pairsets> --neutral-probe <pinned-prior-neutral-diagnostic>`.
These are the same existing private fixture and source-only dependencies
described in the prior neutral diagnosis. No files written by this
diagnostic. NumPy and SciPy already available; no new dependency added.

For every finite overlapping XZ projection of an upper/lower triangle,
the vertical difference is an affine function of X,Z and the unknown
Y displacements. Constrain it nonnegative at all vertices of the
overlap polygon (also at represented degenerate boundaries).
This constrains the entire finite polygon, not just a few point samples.
The 137 selected source segments have their midpoints strictly inside
both projected triangles (minimum projected barycentric 5.531439e-5),
with positive polygon overlap area. A nonnegative affine function
that is zero at an interior point must be identically zero throughout
the polygon. Hence preserving this particular interior trace implies
coinciding planes for every selected pair.

The actual source pair graph of those 137 pairs is **one connected
component of 136 distinct triangles and 129 vertices**. Exact plane
coincidence is transitive, so all 136 must lie on a single plane.
But 4 of its source vertices belong to the fixed exterior perimeter.
The exact rational determinant of their three difference vectors,
computed from the original finite IEEE binary32 coordinates, is

`23917325206107 / 37778931862957161709568 m^3`

which is nonzero (6.33086326868e-10 m³). The original fixed point byte
digest is
`9c733ec5f1df8f7c90b3125db1d1cd700c90b5c69b78318ed9a808e8467f18d3`.
Taking the fixed triple with largest absolute projected double area
(29.2672819858 mm²), the remaining point lies 0.02163119647 mm
vertically off that plane. This is an exact noncoplanarity witness;
its decimal magnitude is not a contact tolerance. Synthetic coplanar
and noncoplanar determinant controls pass.

| Numerical cross-check on the same contract | Result |
|---|---:|
| All projected overlapping face pairs | 983 |
| Finite inequalities (polygon vertices) | 3,620 |
| Initially negative finite-vertex height gaps | 1,314 |
| Initially negative fixed-only rows | 0 |
| Initial minimum gap across every overlap | -0.8282143 mm |
| Closure equality rows | 557 |
| Unknown local vertical coordinates | 220 |
| Numerical equality rank | 125 |
| Equality least-squares max / RMS residual | 0.00053704 / 0.00008050 mm |
| HiGHS minimum L-infinity displacement, no imposed upper cap | Infeasible |

The initial minimum here includes all overlapping polygons, not only
the strict 143 crossing triangle pairs under the earlier normal guard.
The linear-program constraints use the same full exact trace and fixed
perimeter, with no cap imposed. The exact rational geometric proof
does not depend on numerical solver tolerances. Even an unbounded
vertical displacement cannot satisfy the fixed perimeter and this
particular connected interior contact band. It would also flatten
the local lip pair through a 136-face shared plane, which is not an
acceptable explanation of natural curved lip shape.

## Outcome and limitations

HOLD at the necessary-condition stage (final observed diagnostic 2.62 s
CPU). No candidate geometry exists under this precisely stated
family, so **no actual before/after candidate render was fabricated or
attempted**. The previous actual fixed neutral portrait renders remain
unchanged. No raw/derived asset was uploaded. The old 143 strict pairs
and independent oral sock/hard pairs (75 raw/100 fixed actor) still
exist. No tooth/eye/other face change, no topology edit, no tolerance
widening.

This does not prove all 3D lip repair impossible. It proves that
preserving the existing particular interior trace while vertically
separating the triangles under fixed projections/perimeter is not a
valid minimal route. A future genuinely curved contact would require
an independently identified conforming contact boundary or 3D
surface correspondence, with immutable exterior continuity, oral
geometry and actual finite collision checks. Any new surface candidate
must independently retain natural appearance and show real matched
renders; do not reinterpret the HEAD sticky-lips term, force
coplanarity of the entire mouth, or relax the strict intersection gate.
