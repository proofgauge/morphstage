# Exact source-root incidence vs native float32 rounding — diagnostic only, HOLD

Parent `e1f752e763f0dc34a93602211fa683ea0113ed0c` contains the actual
71 selected curves with all measured exposed finite-radius intervals
clear, but the hardened source-root test still HOLDs 40 rows and the
old engineering conditions still fail 20 rows. This branch diagnoses
those existing **stored native root coordinates**, never moves or
"corrects" them, never expands a root exception, and does not decide
that numerical smallness overrides actual source-face crossing.
The separate ear/scalp semantic mask research is not included; this
task uses the original unchanged 71-row pool and source faces.

Authentic verified local restored/calibrated Body4.0 head SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
athletic morph idle t=0, Blender 4.3.2 CPU. Reconstructed e1f752e's
actual 71-path geometry, including its root and middle research edits,
only to read exact root/shaft representation and verify source data.

## Three distinct objects

1. **Actual skin triangle.** Constructed the Blender skin mesh through
   the same `GnmScene._make_mesh` entry and `_part_indices(...,"skin")`
   used by the renderer for this posed geometry; evaluated mesh is
   read with identity object transform, no geometry modifiers.
   All assigned source root triangles are present in its triangle
   topology with matching winding. Its direct and evaluated vertex
   arrays, entire actual pose vertex array and selected root triangle
   coordinates were all identical at the **float32 uint32 bit level**,
   not merely equal numeric values.
2. **Mathematical root** on that particular float32 triangle. Let Vᵢ
   and wᵢ denote the *stored binary* source vertices and immutable
   stored barycentric weights interpreted as exact rationals;
   W=Σwᵢ>0. The proportion-preserving mathematical reference is
   P*=Σwᵢ Vᵢ/W. Normalization here is only reference arithmetic; it
   is not an edit to the actual binding or weights. With
   N=(V₁−V₀)×(V₂−V₀), N·(P*−V₀)=0 identically.
3. **Actual native root** P. Read actual direct native position
   attributes and Geometry Nodes evaluated positions from the
   explicit dense native POLY object. Its root coordinates remained
   exactly the original comb's stored float32 root values through
   all prior edits. Independently verify true uint32 bit equality
   of the entire actual 71×85×3 evaluated position buffer with the
   proposed stored buffer, every 71×85 radius, all roots and direct/
   evaluated root position values. Signed zero differences would
   have been detected by these checks. Thus native transfer produced
   **zero** root discrepancy; it did not gradually dislodge the roots.

## Exact rational representation and checked rounding-bound decomposition

Use exact rational arithmetic on the actual binary input values, not
decimal-rounded readouts. Let U=Σ wᵢ Vᵢ (without normalization),
D the output of the actual three-product float32 dot replay, C
the root after any divergence branch's original dominant-guide
subtraction/addition, and P the Blender native root. Replay the
same source guide point calculations, same actual weights,
shape, and divergence decision for the exact 71 pool.
The executed guide-root coordinates and float32 replay roots both
match the actual stored float skin / original comb values bit-for-bit.

The vector identity is exact:

    P − P* = (U−P*) + (D−U) + (C−D) + (P−C).

The four terms are respectively proportional-weight sum representation,
finite dot calculation, original guide interpolation roundoff, and
native transfer. Projecting this identity onto the **actual source
triangle's exact N** gives an exact signed-plane determinant
decomposition. Euclidean signed plane height for presentation is
determinant / ||N||; all side classification and exact equalities use
the underlying rational determinant, not the rounded displayed height.

For the direct three-product float32 dot (at most three rounded
products and two additions under the usual IEEE round-to-nearest
normal-range model), use the conservative standard
γ₅ = 5u/(1−5u), u=2⁻²⁴, per-coordinate bound
γ₅ Σ|wᵢ Vᵢ[k]|. This follows by accumulating the standard rounded
operation multiplicative error factors; fewer FMA roundings cannot
increase that bound under the same assumptions. Normal-range
conditions and exact observed rational differences are checked
rather than accepting an unexamined operation count as a proof.

For the divergent original guide root rewrite, with a the actual
dominant float root, the original operations at root zero are
s=fl(D−a), C=fl(a+s) (unit fade multiplication is exact);
the per-coordinate allowance u(|D−a|+|a+s|) is checked along with
both actual exact sub/add inequalities. Nondivergent paths have
no such allowance. Exact (U−P*) magnitude is added directly,
including the actual stored sum-of-weights departure from unity.
Exact verified zero native-transfer discrepancy is added as zero.
Take the dot absolute upper bound Σ|N[k]| B[k].
All bound checks are performed as exact rational inequalities.
The old actual .5µm-coordinate guard is also checked directly
against ||P−P*||² as an exact rational squared-distance inequality,
not inferred from the looser conservative plane bound.

Separately, bracket each exact P* coordinate by its adjacent float32
values and use exact rational distance plus ties-to-even to identify
its componentwise nearest representable output, including a
double-rounding sanity bracket check. This reference array is
**never** passed to production or the Blender hair object.
It tests whether simply evaluating the normalized root perfectly
then nearest-rounding would guarantee incidence. It would not.

## Measured original fixture results — no edits

| Item | 71 actual roots |
|---|---:|
| Exact mathematical normalized source incidence | **71** |
| Mathematical point already exactly representable in all 3 float32 coordinates | 0 |
| Unique componentwise exact nearest float32 position | 71 |
| Actual root native bit-identical to old comb root | **71** |
| Actual skin source triangle / vertices bit-identical | **71 source faces** |
| Actual stored native root exact source-plane determinant negative / positive / zero | **40 / 31 / 0** |
| Normalized-reference nearest-float32 determinant negative / positive / zero | 37 / 34 / 0 |
| Unnormalized-reference nearest-float32 determinant negative / positive / zero | 35 / 36 / 0 |
| Actual root matches normalized-reference nearest float32 **bits** | 25 |
| Actual root matches unnormalized-reference nearest float32 **bits** | 27 |
| Stored weights sum not exactly one | 55 |
| Original divergence root interpolation invoked | 60 |
| γ₅ direct dot, divergence sub/add, normal-range and full rational bound checks | **71 / 71** |
| Exact actual normalized-anchor distance ≤ existing .5µm | **71 / 71** |
| Actual negative root later crosses its *finite* source triangle | **40 / 40** |

In particular, among the 40 actual negative roots, the unique correctly
rounded normalized reference would itself still be negative on 30
and positive on 10. Conversely, seven of the 31 actual positive
roots would have a negative normalized-reference nearest result.
So neither naive normalization nor an a priori nearest calculation
is an incidence-preserving float32 representation rule for this
mesh. It cannot justify relabelling any actual root PASS.

Actual stored sum-of-weights error range ±3.7252903×10⁻⁸. Largest
exact normalized-anchor displacement 0.194258µm (the earlier
unnormalized reference gave 0.144028µm; these are different
reference definitions). Actual signed normal source height on the
40 negative roots was −0.087470 to −0.000080µm; positive heights
0.000565–0.098587µm. Exact signed components, shown in µm:
- proportional-weight sum: −0.035236 to +0.049568;
- float32 dot: −0.112246 to +0.108039;
- divergence sub/add: −0.000036 to 0;
- native transfer: exactly zero.

For the negative roots, the largest negative component is direct dot
on 28 paths, proportional weight sum on 12 paths. The conservative
signed normal error bound ranges 0.028438–0.677667µm; its upper
bound is not a new root tolerance and can be looser than the
existing .5µm position gate. All actual coordinate deviations are
independently proved below that .5µm gate using exact squared distance.

For each actual negative root independently intersect its first native
link with its own exact source plane using rational determinants:
t=−D₀/(D₁−D₀). All 40 have t>0 and D₁>0, and the exact crossing
point has all nonnegative triangle barycentrics (minimum coordinate
across these positive-arc crossings 0.016505). Real positive arc
crossing distances range 0.000155601–0.158027002µm, not an abstract
plane outside the triangle or an exact t=0 root attachment.
All continue to be **source-root HOLD**. This confirms the cause is
stored source root representation rather than a later native geometry
update, but it does not turn an actual below-plane stored coordinate
into an approved exact attachment.

## Disposition

No root, radius, binding, renderer, geometry, exception, proxy or
threshold has been changed. Old discrete counts still [0 negative
centres, 0 ray hits, 0 projected radius sample failures, **39
vertex-normal proxy failures, 0 bad departures**], 20 failing rows.
The prior 40 actual strict source-root HOLDs survive unchanged.
The prior local exposed-radius 71/71 evidence is not expanded into
a whole-path proof. Do not classify a mathematically incident
reference point or a conservative rounding bound as a physically
exterior actual native root. A future separate geometry-representation
design would need to respect the fixed source identity and the
actual display geometry rather than merely biasing root coordinates
above the surface. No such design is implemented here.

Reproduce: `tests/diagnose_native_root_rounding.py` with Blender 4.3.2
and the pinned private pack; returns HOLD while actual source-root
or old proxy failures remain. Five synthetic rational/roundoff
control groups passed: non-unit weight sum, exact nearest-even tie,
source-plane crossing decomposition, divergence sub/add and signed
zero bit equality, and unique componentwise nearest math-root
rounding with a negative source-plane determinant. No full 120k,
production/main/PR18, paid dependency or artistic change.
