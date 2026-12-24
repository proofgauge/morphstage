# Opt-in finite static triangle contact diagnostic (research HOLD)

2026-12-25 JST; based on main `b33712c8facedd6fec6c865a086f899a95612d4a`.
This is an explicit diagnostic, **not a validator replacement**,
collision response, new production feature, or change of physical
threshold. No new dependency, raw assets, network, costs, workflow or
automatic tests. Existing collision code and tests are unchanged.

## Why the point gate is not a finite face gate

The current main
[collide.py](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/blender/lib/collide.py)
sets BODY_CLEARANCE = .008m, LAYER_CLEARANCE = .006m,
SHELL_LAYER_CLEARANCE = .014m. SurfaceHash queries vertices, not
finite triangles, and project_against_sources constrains the
corresponding vertex's normal gap. Existing
[test_cloth_collision.py](https://github.com/proofgauge/morphstage/blob/b33712c8facedd6fec6c865a086f899a95612d4a/tests/test_cloth_collision.py)
uses those source gaps, sampled legacy vertices/centers, and
source layer correspondence/poke tests. All remain required.
The 14mm source-shell gate is **not** a 14mm unsigned exact face
distance. Do not replace it with the 6mm finite unrelated-layer
screen or claim that the latter proves layer order.

On the prior unaccepted actual raised-arm fixture
[1d97152](https://github.com/proofgauge/morphstage/commit/1d9715286ccc6c89738317504c4fd61198ae0312),
the old vertex nearest pass alone extends the source edges
11118–11776, 11118–11119, 12768–12770. The latter was finite
edge-clear at 8mm before the nearest projection, yet the old
projection stretches it 2.432mm to 38.831mm and introduces one
strict finite edge/skin intersection. The first grows from
0.974mm material length to 26.193mm before collision and 42.577mm
after collision. Every old source/point endpoint gap passes. Its
finite contact failure cannot be repaired by reducing/loosening
the source-normal gap. Prior single sleeve candidate
[e06ce50](https://github.com/proofgauge/morphstage/commit/e06ce5094e642a3bf4ab4381a80b48c02250e35d)
removed many old skin contacts but created new 8mm deficits,
self crossings and width increase, while maintaining five material
paths. That demonstrates why contact AND material measures are
needed.

## Contract used by the diagnostic

- Inputs use unchanged world-space metres, finite coordinates
  and integer triangle IDs. One test distinguishes each ordered
  cross-mesh pair (face i, face j) and each unordered self pair
  i<j, with stable original face IDs. Geometry and topology are
  reported separately. Selected face IDs preserve global indices.
  Do not count two transverse primitive witnesses as two triangle
  pairs. Directed edge-face and inclusive boundary witness numbers
  can exceed the number of distinct pairs.
- Expanded AABB broadphase: if true Euclidean gap <= r, each axis
  interval gap <= r (otherwise the norm would exceed r). Include
  each B box whose x-min is <= expanded A x-max, then all three
  axes' inclusive overlap. Sort x-min once; retain full extents;
  no grid occupancy limit, nearest filtering, triangle-center
  filtering, or capped candidate list. Extend by requested
  clearance + prior 0.01mm band + 1nm geometric diagnostic band,
  with outward float64 nextafter at the query bounds. Independently
  enumerate every box pair in the selected small scope and compare
  sets. This proves the stated AABB candidate coverage on the
  tested arrays, not a certified real arithmetic predicate for
  all possible extreme inputs.
- Disjoint finite triangles: both directions of vertex-to-closed
  triangle distance (including boundary) and all nine edge-to-edge
  distances. A separate directed edge/face intersection test
  catches a transverse edge cutting through a face even when all
  nine edge pairs and six vertices have positive gap. The fixed
  synthetic control proves that negative case even when those
  primitive distances alone all exceed 8mm.
- `strict_interior_cross` uses opposite side plane distances and
  internal segment fraction and target barycentrics; force gap
  zero on that witness. It is *not* the only contact class.
  `boundary_contact_or_near` includes edge/vertex/near-plane
  contacts, `coplanar_overlap_or_near` finite projected overlap,
  `coplanar_boundary_or_near` near-zero boundary contact. They
  explicitly cover floating numerical ambiguity; not exact
  orientation predicates. Report `degenerate_unresolved` for
  very small altitude, `coordinate_precision_unresolved` for
  coordinates too coarsely represented for the declared geometry
  tolerance. Inputs are locally translated/scaled; a 1nm geometric
  near-contact band in these numeric predicates is not physical
  cloth thickness. Nearly parallel and coplanar exact predicates
  are not interval certified. Diagnostics do not equate uncertainty
  with clearance.
- Finite unsigned gap below existing clearance minus the previous
  0.01mm numeric band records `deficit`. Values within the band
  on either side remain `threshold_band`, never silently accepted.
  Above that band on disjoint pairs is `diagnostic_separated`,
  not physical pass. A zero positive clearance self-crossing still
  reports strict crossing and `unresolved_contact`; its lack of
  positive-gap deficit does not make it safe.
- For same-mesh topology: do not compare a face with itself or
  double count a face pair. Shared index identity is exact, not
  spatial proximity. Duplicate face index sets explicitly
  reported. Distinct noncoplanar valid faces sharing an edge
  meet on the common edge of their distinct planes; report
  `shared_edge_expected_contact` separately, not a nonadjacent
  collision. Shared-vertex, or near-coplanar shared-edge cases
  without a proven extra overlap are unresolved, not individually
  cleared. Strict transverse crossing or projected extra overlap
  is reported even for shared topology. An authored seam requires
  separate oriented no-fold-over/area and shared feature-specific
  validation. The small diagnostic neither discards all adjacent
  pairs nor asserts their full physical admissibility.

The diagnostic is static and unsigned, not a signed volume test.
A fully enclosed disconnected garment may have positive unsigned
gap; a self-intersecting skin or open surface may not define
inside/outside. Separate robust orientation/watertightness and
inside/outside checks are necessary where applicable. No swept
contact/CCD, collision response, solver, constitutive material law,
real dimensions, or time-dependent acceptance. Extreme
near-degenerate/coplanar cases can remain unresolved; whole mesh
degeneracy audits would also be required outside the queried
candidate set.

## Actual small CPU verification; prior research scope, not main's body

Use the exact authorized Body4.0 source (official hash
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`)
and separate prior 1d97152 research checkout; same actual C/D/B
135° athlete at .36s, zero wind, no body or arm changes. The
6 incident top-triangle IDs 4508, 5706, 7091, 11840, 13039,
14429 attach to the exact three previous edge witnesses. Target
top has 14,674 faces. Query these six against all 63,496 usual
skin faces, all top triangles (self), and all 3,400 bottom
faces. Old legacy point/body/layer gates PASS/PASS, exact old
arrays. Body broadphase and old independent finite probe both
run; no source data uploaded.

| Measured pair class | Pre-projection | Legacy final | Introduced pair IDs |
|---|---:|---:|---:|
| Body strict finite crossing | 12 | 28 | 20 |
| Body 8mm deficit | 112 | 174 | 110 |
| Unrelated self strict crossing | 7 | 4 | 1 |
| Bottom 6mm deficit / crossing | 0/0 | 0/0 | 0 |

Body strict pair IDs match the older independent probe exactly
(12/28, no only-in-either); body deficits count matches 112/174.
The new primitive-witness counts 24/56 separately identify
multiple directed witnesses within the same triangle pair.
For self, there are 48 shared-vertex-unresolved and 15 distinct
shared-edge-expected-contact pairs in both sampled states.
Because the zero self clearance screen counts strict or
uncertain-contact separately, none of these 63 shared pairs is
mistaken for 63 unrelated crossing pairs. No claim that they
are globally safe. One new unrelated self crossing remains
despite a reduced count. Bottom has no expanded-box candidate
in these six faces; this is not the whole bottom or 14mm source
layer proof.

Exact final-source CPU timings (elapsed, concurrently used cloud
CPU, one thread of NumPy BLAS, no speed claim):
| Query | Pairs pre/final | broadphase s pre/final | narrowphase s pre/final | oracle missing/extra |
|---|---:|---:|---:|---:|
| Body | 323/517 | .052/.172 | 1.983/5.050 | 0/0 both |
| Self | 163/239 | .139/.020 | 1.414/2.622 | 0/0 both |
| Bottom | 0/0 | .007/.002 | <.00001 | 0/0 both |

The exhaustive AABB oracle was .117/.145s body, .013/.048s
self. The old independent body probe was 1.754/2.111s.
A prior same fixture execution before adding precision/primitive
report metadata took .049s/ .874s pre-body broad/narrow; the
machine is shared and the scalar classifier has deliberate
diagnostic overhead. Six selected faces only; do not extrapolate
to all ~15k garment faces, 25fps, realtime or a throughput
improvement. No default per-frame validation introduced.
Both actual and separate controls exited 0 purely as commands;
the geometry result is **HOLD**, not safe.

Controls: closed disjoint distances, transverse interior witness
despite point/edge-only distances above 8mm, endpoint contact,
coplanar overlap and boundary, near-coplanar uncertainty, duplicate
topology, shared edge expected contact, degenerate and extremely
coarse numeric inputs, 7/8/9mm gap classes, face permutations,
independent broadphase AABB oracle on negative coordinates/random
and long/slender face arrays (340 cross pairs, 360 unordered self
pairs; exact equality, no misses). This is a small fixture suite,
not exhaustive robust computational geometry.

## Necessary combined next acceptance contract

Do not accept sleeve width/length as separate from physical
contact. Hold same material IDs, lengths, indices, path endpoints,
body bones and original user-selected sleeve size; measure the
five material paths, actual local root/mid/cuff cross sections,
max and p95 absolute log edge strain, area, orientation, and
self/layer/skin pairs together on the *same* positions. A change
that improves average strain but introduces crossings, enlarges
the root or changes fixed paths fails. Compare exact pair IDs,
not just totals; pre-existing defects are never true acceptance.
No new strain or fabric bounds are inferred from a flawed model.

The independent earlier
[contact contract](https://github.com/proofgauge/morphstage/blob/19f8e7b11b95f374a336b8cf519bbdffaf2bfa9f/docs/finite-cloth-contact-validation-20261225.md)
highlights signed containment, robust boundary and temporal
testing. Primary references checked on 2026-12-25 JST:
[Bridson, Fedkiw & Anderson (2002)](https://physbam.stanford.edu/papers/stanford2002-01.pdf)
separates resting contact and geometric collision handling;
[Li, Kaufman & Jiang (2021)](https://ipc-sim.github.io/C-IPC/file/paper_small.pdf)
couples contact, material strain and thickness;
[Wang et al. (2021)](https://continuous-collision-detection.github.io/tight_inclusion/)
demonstrates the challenge of robust CCD and degenerate cases.
No paper algorithm/code, geometry, strength/strain values,
or CCD guarantee copied/imported. The diagnostic is one narrow
precondition check and provides a concrete reason to keep the
legacy point protocol AND a true finite-contact/material protocol
independent until a coupled approach actually passes.

## Run explicitly

```sh
python tools/diagnose_finite_triangle_contact.py --controls
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_finite_triangle_overhead_replay.py \
  --research-root /path/to/unchanged-1d97152-checkout \
  --weights /private/gnm_body.npz --asset-dir /private/legacy-pack
```

The second command intentionally needs the separate fixed research
tree to reproduce its C/B/D fixture, not unverified/adopted current
main body. The research-root is an explicitly local trusted
checkout, not a URL or network fetch. The standalone diagnostic
uses no such external checkout. No runtime code changed. No new
artistically valid render, body pose adoption, or garment solution.
