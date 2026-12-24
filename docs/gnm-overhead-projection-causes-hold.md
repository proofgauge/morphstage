# Actual raised sleeve: source/nearest projection amplification witnesses

2026-12-25 JST. Parent `e06ce5094e642a3bf4ab4381a80b48c02250e35d`.
Source-only numeric investigation. No clothing, body, rig, pose,
garment collision gate, runtime, production branch, dependency,
or cost change. This follows the rejected local edge relaxation
and the same unaccepted athlete C/B/D actual 135-degree right-arm
fixture at .36 s. The exercise is not a new solver or body remedy.

## Method

Use exactly the previous official GNM Body4.0 weights and C/D preparation,
same 135° absolute humeral orientation, B-shoulder actor bind, no
wind, fixed C source pattern, full sports sleeve and legacy lower
reference. Actual 7,468-row top; 7,682 right-arm source eligible
edges (arm weighting >= .5 and hand weighting < .5). Run old
functions with capturing wrappers, preserving their inputs,
order, clearance constants, and output; run again uninstrumented.
Raised top, body and joints are byte-for-byte identical. All
per-operation captured inputs match previous outputs; final
evaluated top equals captured final. Legacy 8/6/14 tests PASS/PASS.

Select no more than three distinct existing material edges, by
maximum final length ratio, then highest ratio increase excluding
the already selected edge, then highest absolute increase excluding
the two previously selected edges. The true global largest ratio
increase is the first edge (16.81458). Third case is largest absolute
length increase (36.39936 mm). Use exact source IDs only, not raw
asset coordinates. Decompose the full old pipeline
`source projection -> nearest point projection -> source projection
-> shell-layer projection -> source projection`.
Replay the actual nearest point iteration just for the selected
endpoints, assert the identical float32 final endpoint. Compare
the actual finite skin triangular surface's distance from each
edge: expanded AABB by the existing 8mm, point-to-triangle
distances at both endpoints, three edge-edge distances, and
strict segment-interior vs triangle-interior intersection. Every
culled triangle cannot be below the 8mm threshold. The measured
minimum is of the expanded-AABB candidate subset. This finite
edge measurement is static, excludes coplanar/boundary crossing
classification details, and does not test the whole cloth face,
self-contact, or time intervals. The earlier full incident-face
experiment separately rejected the candidate.

## Causation isolated: legacy nearest **alone** lengthens the three edges

| Actual source IDs | Rest mm | Lower mm | Pre-collision mm | Final mm | Gain from nearest mm | Final / rest |
|---|---:|---:|---:|---:|---:|---:|
| 11118–11776 | .974405 | 3.397541 | 26.192843 | 42.577044 | 16.384201 | 43.695448 |
| 11118–11119 | 2.606219 | 3.345533 | 23.636758 | 45.410049 | 21.773291 | 17.423729 |
| 12768–12770 | 18.466529 | 16.496767 | 2.432135 | 38.831498 | 36.399363 | 2.102804 |

All three other source projections and one shell-layer projection
each produce **exactly 0mm** endpoint movement on all three edges.
None of the selected source IDs is shared with the bottom layer.
The actual posed source body edge itself measures 21.936645,
19.132546, and 3.083902mm respectively: the skin/deformer has
already stretched/collapsed the material before collision.
This distinguishes the two failure stages.

For the first edge, source endpoint 11118 stays on closest skin
vertex 11866 and moves 4.909440mm. Source endpoint 11776 starts on
skin vertex 11112, signed gap +2.517mm, moves 5.483mm. This
changes nearest to 11106, signed gap −11.201mm, which demands a
further 19.201mm push by the old rule. Final movement 24.299mm.
The two endpoint steps are replayed exactly. In edge 2 the second
endpoint 11119 changes closest skin vertex 11393 -> 13498 -> 11389
and has signed gaps −4.215, +3.518, −5.729mm; the final nearest
normal is nearly orthogonal/opposite to the corresponding source
normal (dot −.041801). This is not shell-layer inflation.

The third edge supplies the strongest negative control. Initially,
both source-normal gaps exceed 14mm, and the actual finite edge
has **zero 8mm deficits**, no strict crossing. The finite
expanded-AABB subset has a minimum distance 10.443687mm (omitted
triangles cannot be within 8mm). It is therefore already
clear for this finite edge-distance metric; no claim about all
incident triangles. Its first endpoint remains stationary. Its
second endpoint's closest vertex changes 11844 -> 11805 -> 11760
-> 11088. Signed gaps +2.260, +.536, −8.240, +.100mm cause pushes
5.740, 7.464, 16.240, 7.900mm, net 36.965505mm. Now the same
edge actually intersects a skin triangle. These are the *old*
solver's steps, not a hypothetical candidate.

| Material edge | Finite initial strict hits / below8 | Final strict hits / below8 |
|---|---:|---:|
| 11118–11776 | 0 / 12 | 1 / 15 |
| 11118–11119 | 3 / 27 | 3 / 43 |
| 12768–12770 | 0 / 0 | 1 / 13 |

Every final endpoint source-normal gap remains >= 14.5857mm;
every final closest-vertex signed gap satisfies the original 8mm
numerical clearance within float32 rounding (minimum 7.999994mm).
A passing point gate is **not a finite cloth edge clearance**.

## Discrete nearest selection creates a discontinuous correction

On each exact pre-nearest edge, locate a real nearest-vertex
switch by probing the actual skin hash on the edge and bisecting
a bracket. Evaluate the old one-sided correction
`max(0,c - dot(x-b,n))*n` arbitrarily close across that switch
(with float32 coordinate resolution). The first detected switch
is reported, not claimed to be the global maximum. No point is
moved in the real cloth.

| Edge | Query separation mm | Closest ID change | Normal dot | One-sided correction difference mm |
|---|---:|---|---:|---:|
| 11118–11776 | .000803636 | 11866 -> 11865 | .984302 | 1.932839 |
| 11118–11119 | .000696380 | 11866 -> 11120 | .912189 | .594836 |
| 12768–12770 | .000592476 | 11847 -> 11844 | .985770 | 6.493982 |

For the third, despite nearly parallel normals and almost equal
nearest distance (11.992394 vs 11.992634mm), the signed offsets
are 8.714746 vs 1.506018mm. The old tangent halfspace decision
jumps from no push to 6.493982mm for a submicron query separation.
This is a finite measured jump in the old nearest field at the
actual body pose, not a proof of mathematically infinite derivative
at all contacts. Simple interpolation/blending of those normals
would not guarantee retaining the second required point halfspace.

As a purely mathematical probe at each bracket midpoint, solve the
minimum Euclidean displacement satisfying **both frozen** point
halfspaces simultaneously by enumerating their active sets.
These models are nonempty; required shifts 5.107237, 1.449142,
6.494158mm respectively, so merely replacing a unilateral push
with the two-point intersection cannot be assumed to restore
material dimensions or finite contact. The two-plane solution is
not a feasible garment solver and was never applied.

## Narrow local necessary bound and decision

Keep one existing final edge endpoint fixed at \(p\). Hold the
other endpoint's actually observed final nearest body plane
\(n\cdot x\ge h\), with \(h=n\cdot b+0.008\).
The original source-normal plane can also be retained. For any
possible other endpoint \(x\), Cauchy-Schwarz gives the necessary
length lower bound
\[
\|x-p\| \ge \max(0, (h-n\cdot p)/\|n\|).
\]
Use the maximum of those two lower bounds, no new physical strain
threshold, no modification of original source/point gates. The
other final neighbor held fixed, the old nearest plane of the
more displaced endpoint alone imposes:

| Edge | Required minimum (mm) | Original rest length (mm) | Lower actual material-edge length (mm) |
|---|---:|---:|---:|
| 11118–11776 | 35.219945 | .974405 | 3.397541 |
| 11118–11119 | 34.587667 | 2.606219 | 3.345533 |
| 12768–12770 | 38.600669 | 18.466529 | 16.496767 |

Thus restoring either the exact rest edge or its measured lower
length by **moving just that endpoint**, while retaining its
observed fixed nearest halfspace and opposite end, is impossible.
For the second edge even its source plane alone imposes
4.041327mm under that fixed-neighbor contract. This is a
necessary impossibility for the named local model, *not* a claim
about all cloth, allowing differently moving boundaries, changing
nearest feature sets, or the real body's geometric envelope. No
absolute material constraint is inferred from the existing
incorrectly deformed lower reference.

A future contact contract must validate actual finite geometry,
rather than simply push by a discontinuous nearest-point normal:
source attribution/material path remains fixed; a legitimate
finite obstacle contact (including edge/face interior) must be
coupled to material length, area, fold/orientation, and layer/self
constraints. The existing source normal and 8/6/14 checks must
remain in place unless replaced by an independently specified
stronger contract, *not* silently removed by smoothing, ignoring
vertices or enlarging the sleeve. For time-dependent cloth, a
true swept contact check is additional. The actual raised skin
already crosses itself (parent), so its physical inside/outside
is not generally well-defined near this defect. No new solver
or safety/visual claim; HOLD. Further source-only point projection
or simple material correction cannot establish the user's sleeve
request without that contact/body geometry contract.

## Reproduction / tests

```sh
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_overhead_projection_causes.py \
  --weights /private/gnm_body.npz --asset-dir /private/legacy-pack
```
Same prior official GNM pinned revision and weights SHA
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The actual C/D corrective hash matches the prior
`3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`.
Actual run exit 0; added independent numerical controls (same
source functions, --numeric-only) passed separated/strict-cross
fixture, two orthogonal halfspaces minimum, contradictory parallel
halfspace failure, and analytic fixed neighbor 20mm bound.
No actual raw coordinates/asset bytes or photographs uploaded.
Elapsed about five minutes. Same primary references/photo
observations as parent sleeve research; no new body conditions
or unnecessary broader parameter sweep.
