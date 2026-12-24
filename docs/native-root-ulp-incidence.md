# Complete float32 neighbourhood incidence diagnosis — all 40 HOLD

Parent `ba3cffd3dba7d30d79f6c4c2d53f9a4559a124eb` established exact
mathematical source incidence and actual stored root sign differences.
This task does not alter any root or offer an alternate native root
coordinate. The sole question is whether the current mathematical
root identity and existing 0.5µm coordinate limit admit a float32
point **exactly on the same actual source triangle**. No ear mask
migration, alternate topology, renderer, tolerance or old gate change.

Actual unchanged pool fixture: same verified restored/calibrated Body4.0
pack SHA256 `4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
athletic morph idle t=0, Blender 4.3.2 CPU. Reconstruct the exact original
71 fixed root values using actual native curve evaluation and the same
skin renderer mesh construction. The evaluated Blender skin vertex
buffer is uint32 bit-equal to the float32 posed positions; the selected
triangles are present with matching orientation in actual skin topology.
The root and dense position/radius readback is uint32 bit-equal; the
replayed root is also bit-identical to the original comb root.
The earlier ba3cffd actual combined e1f result proved these original
root bits were retained through all subsequent corrections. Here
only the root representation is reexamined; this is deliberately **not**
another 71-path whole-shaft actual contact test. All 40 original
negative source signs and 31 positive source signs reproduce.

## Exact finite search contract

For each actual root, let P* be the exact normalized barycentric
mathematical source point on the actual dyadic float32 triangle, and
C the existing double-precision evaluated barycentric reference used
by the prior coordinate guard (same stored weights and posed vertices).
A putative coordinate must satisfy **both** unchanged 0.5µm limits

    ||P−P*||² ≤ (0.5µm)²,    ||P−C||² ≤ (0.5µm)²

and lie **exactly** on the source plane, and inside the finite source
triangle. Requiring both means the new mathematical reference cannot
silently expand the existing canonical guard. This does not permit
movement of the current point; it only defines the bounded existence
question. The original native root itself continues to have a negative
exact determinant on these 40. The proof's domain is this joint
neighbourhood, not the entire plane or a sphere around an unrelated
anchor.

Each eligible coordinate is in the intersection of the two closed
scalar intervals of radius 0.5µm about P* and C. Use the exact rational
bounds to obtain all representable finite binary32 words in that
scalar interval, with exact bracketing and outward-adjacent-word
checks. IEEE sign-mapped integer word ordering is monotone on
finite values; both signed-zero words are included if permitted,
and distinct exact rational points would be deduplicated.
Check the actual stored root ±1 adjacent word per dimension and the
exact nearest-float mathematical reference ±1 word per dimension
for local evidence; these windows alone cannot prove global absence.

Obtain the exact rational oriented plane N·P=B using the stored source
triangle. At least one component Nₖ is nonzero. Select a nonzero
axis k such that the product of the other two scalar word counts
is minimal. Exhaustively enumerate all words for those two coordinates
x,y; for each solve the third coordinate **exactly**:

    z=(B−Nᵢ x−Nⱼ y)/Nₖ.

This enumerates every possible plane-incidence point of the continuous
axis-aligned bounding box that also consists wholly of float32 words:
any such point determines one enumerated pair and its unique exact
third coordinate by that expression. If z is bounded by the third
scalar interval and round-trip float32 exact rational equality holds,
it is a representable word. Exactly representable binary32 values
are themselves exactly representable in binary64; no approximate
epsilon incidence test is used. If such a point exists, check
the exact two squared-distance bounds and exact finite-triangle
barycentric incidence before counting it. Candidate coordinates
are never returned, stored, chosen or loaded into the scene;
only counts, completeness and scalar distance minima are output.
When the pair budget of 250,000 per root is exceeded, the result
is UNKNOWN unless a limited neighbourhood independently proves
existence (and complete count remains unknown). This is a bounded
research computation, not an unbounded integer-lattice solver.

## Actual 40 negative roots: complete absence

| Evidence | measured result |
|---|---:|
| Original negative roots audited | 40 |
| ±1 adjacent-word window about actual root, 27 combinations per root | 0 exact qualifying points |
| ±1 adjacent-word window about normalized-reference nearest, 27 per root | 0 exact qualifying points |
| Complete finite two-axis solves | **40/40** |
| Budget-truncated or unknown rows | 0 |
| Exact pair solves total | **66,926** |
| Pairs per root | 1,072–9,666 |
| Equivalent full scalar-box Cartesian word triples | **78,438,479** |
| Largest full scalar-box word count | 20,752,902 |
| Exact plane-representable word hit within complete joint coordinate boxes | **0** |
| Exact plane+finite triangle+both sphere qualifying points | **0** |

Coordinate scalar word counts (per root): x 134–4,295, y 7–9 and
z 134–8,590. The exact solve was for x on 13 roots and z on 27 roots.
All finite pair loops completed, so this is stronger than not finding
a point in the adjacent ULP windows, and stronger than just a
sphere search: *no* exact plane word point exists even in any
of the 40 joint coordinate bounding boxes.

Every old actual root is unchanged. The mathematical proportion point
is incident in rational geometry but these actual float32 source
triangles have no representable exactly incident point anywhere
within the joint bounded neighbourhood. A different float32
rounding choice within those limits therefore cannot achieve exact
source-face incidence for these particular follicles. There might
be exact incident points farther from these roots or outside one
of the two required coordinate limits; the audit deliberately does
not search or endorse those locations. Nor does this establish the
result for a different root topology, floating mesh coordinate
representation or any additional root.

**Disposition HOLD.** The 40 actual negative-source roots cannot be
fixed by choosing a different exactly-on-face float32 point within
the existing bounds according to this complete search. No root
coordinate selection, displacement, extra representation exception
or gate change was implemented or authorized. The older 20
nearest-normal proxy failures (39 events) are retained independently;
no new whole-shaft verdict is inferred. The source-rounding scale
previously measured must not be mistaken for the separate, much
larger visual ear/root placement issue. No full-density test,
main/PR18 or renderer integration, paid library, or visual
acceptance.

Three synthetic groups passed: exact complete pair elimination
matched independent brute-force three-dimensional enumeration on
fixtures with and without an incident point, exact IEEE zero-word/
closed-interval brackets, and a forced pair-budget case reported
limited existence with incomplete count rather than false absence.
Reproduce: `tests/diagnose_root_ulp_incidence.py` with the specified
verified private GNM pack, Blender 4.3.2 CPU. The original 40 actual
negative roots still cause the entry point to return HOLD.
