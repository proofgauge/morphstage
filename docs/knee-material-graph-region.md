# Required material support region: same knee feasibility model

2026-12-25 JST. A read-only model-specific necessary bound, extending
[ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864](https://github.com/proofgauge/morphstage/commit/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864).
The already rejected one-ring candidate, causal study, accepted sport
hem and all production files are preserved. No new forces, material
properties, body/motion changes, rest edges or support planes here.

## Exact fixed input and proof

Same athletic Greek chiton, .88 length, existing no-external-wind
state, ordered frames 0/1/2 at 24 fps, same 63 right-knee crossings
and 169 local 8-mm deficits. The actual continuous material graph
has 520 rows, 960 triangular faces and 1,480 distinct edges. The
contact core is seven rows in the six actual witnessed cloth faces;
the earlier one-ring patch is 19 rows.

For each of the same 18 conservative support inequalities
`n·x_i >= h` (unit n, same area-weighted skin facet normal and
same 8-mm offset), extend the **identical** ebdc individual
no-worsened-strain upper length
`U_e = L_rest * exp(abs(log(L_old / L_rest)) + 1e-5)`
to every actual material edge. It deliberately includes all prior
deformations; it is not a linen-property measurement. The
shortest path length D_U(i,j) is measured over these upper bounds,
not over the posed geometry's arbitrary spatial distance.

The projection reach of a material vertex j, if it stays at its
old position p_j, obeys `n·x_i <= n·p_j + D_U(i,j)`.
Thus `m_j = h − n·p_j − D_U(i,j) > 0` forces j to move if
that condition is to be met. In fact its displacement along n
must be at least m_j. Use the *same* old 0.01-mm comparison
tolerance for the support residual: report mandatory release only
when m_j > .01 mm and guaranteed movement at least m_j−.01 mm.
Each differing plane direction is treated independently; take
the union of all required rows, never combine unlike directions
in one shortest-path source problem.

## Observed necessary lower bounds (not feasibility)

| Measured quantity | Result |
|---|---:|
| Any fixed-boundary solution must move these material rows | 28 |
| Of these, outside original 19-row patch | 16 |
| Minimum union retaining the original patch | 35 |
| Minimum isotropic topological dilation from core | 6 edge hops (152-row neighbourhood) |
| Minimum isotropic neutral-material graph radius | 377.065004 mm (141-row neighbourhood) |
| Required fixed top/waist rows | 0 of 40 |
| Required original open hem rows | 0 of 40 |

The 28 rows are a necessary set, not a sufficient region. The
35-row union additionally retains the original patch; it is not a
universal lower bound of 35 rows for every conceivable alternative.
The isotropic cardinalities are sizes of whole graph neighbourhoods,
not claims that every member must be moved or freed. Their counts
do not override the fixed waist. Actual neutral material graph
distances use original rest edges and separate from D_U (edge
upper budgets). All boundaries and garment attachment IDs come
from the actual continuous annulus and its original 40-column
construction. The fixed waist is the existing top material ring
rows 0–39, original hem ring 480–519.

The original obstruction remains exactly:
face 614, support row 308, candidate fixed row 311.
The full graph still chooses 308→309→310→311 with edge length
upper sum 271.471753 mm, versus demanded reach 354.185642 mm.
Raw shortage 82.713889 mm. Enlarging the permitted chart without
actually moving row 311 by at least 82.703889 mm along the original
support direction cannot satisfy that inequality.

A farther mandatory row 275 is six graph hops from the seven-point
core (not merely from row 308): raw shortage 9.030545 mm,
guaranteed movement at least 9.020545 mm. The most distant
mandatory rest-geodesic point is row 315 at 377.065004 mm,
at least 18.281534 mm projected movement. At waist row 34, where
the largest waist shortfall occurs, the demanded reach is
427.924993 mm while an allowed edge path upper sum is
663.850105 mm: raw margin −235.925112 mm. There is consequently
no contradiction to the fixed waist *from this necessary test*.
That negative margin is not measured contact clearance, nor proof
that a shared solution satisfies all planes, lengths, areas or
the actual finite surfaces.

## Decision rule

Had any fixed waist row been required to move, the current
whole-graph support-plane/edge-upper model would have been
contradictory without an optimization. Since no such row is found,
the only authorized follow-up is a single candidate whose free
domain is the connected union of the original 19 rows and these
28 mandatory rows. Check connectivity and keep waist/hem fixed;
do not enlarge further on failure. The actual exact body/layer
distance, crossing identities, self crossing, edge/area and
material length gates in ebdc still apply. Necessary reach
conditions do not permit drawing/adopting anything.

The [single connected-union experiment](knee-material-union-rejection.md)
was performed without altering the support directions/offsets or
thresholds; its remaining slack was 103.9976 mm and real new body
crossings remained. It is HOLD. The necessary bounds are retained,
not replaced by a claim of sufficient geometry or a larger untested chart.

The independent [material graph applicability contract](https://github.com/proofgauge/morphstage/blob/e4f0afce3b34ec8083f670d811e5feb07d701dc0/docs/cloth-material-graph-region-20261225.md)
derives a basic two-hop lower bound analytically from the prior
single 311 obstruction. This document measures the complete
18-constraint example incl. the stronger six-hop lower bound.
The graph constraint model itself is conservative, not a global
physical cloth impossibility theorem or a material modulus.

```sh
python tools/measure_knee_material_graph.py
```

This uses the existing local verified pack and diagnostic CPU
acceleration already used for ebdc. No new dependency or raw body
asset added; only original code, procedural material IDs and
aggregate necessary-bound measurements are saved. See
[measurements](qa/knee-material-graph-region.json).
