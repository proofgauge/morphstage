# True-material toga equilibrium: isolated failed one-pose experiment

This candidate is not a production caller or a historical garment reconstruction claim. It
starts from the genuine 17-by-15 open material panel **before** collision
repair rather than treating a severely distorted post-solver shape as a
new rest reference. It extends the rejected PR9 wind/contact diagnostics
without adopting the deterministic wind in main or changing any of the
prior body/covering/raster gates.

## Actual causal evidence (local, scalar-only)

The approved local derived cache contains the same genuine fixed 0.36 s
roman_toga kneel and AA121 wind force on shape-only head bd97aae. Its
official asset identity, fixed source hashes and all array checksums were
verified before use. No cache data, model, posed mesh arrays, or other
derived geometry is published here. The cached final pair had eleven
covered pokes and zero prior sampled body errors. Two local correction
experiments on this already-distorted shape failed (see
[panel-contact-experiment.md](panel-contact-experiment.md)).

A diagnostic cutoff before the expensive collision solver reproduced the
cached actual posed skin points, collision normals, spine and panel
topology byte-identically. This is an observed pre-solver reconstruction,
not a production evaluation, successful renderer or formal CI pass.

- The open panel has 255 vertices and 448 triangles. All eleven covered
  errors are on triangle 372 (five inner vertices, six inner triangle
  centers; closest-point distances 9.36--20.0 mm). The final triangle
  area is 46,960 mm², compared with the panel median 2,005 mm².
  Its edges are 227, 414 and 481 mm. The triangle's normal is almost
  perpendicular to the horizontal spine reference (dot -0.054).
  Its neighbour 373 folds 140.57 degrees; the latter edge spans 561.5 mm.
  Neighbour 371's triangle center is at the existing body margin
  8.0 mm and its body normal dot outward-reference is -0.894.
- Genuine material edges are approximately 32--90 mm. The actual pre-solver
  shape has edge/rest ratio p95 1.022 and max 1.071 (zero edges above
  1.08, though 35 compressed edges are below .92). The final existing
  solver instead has ratio p95 4.979, max 15.049, and 377 edges above
  1.08. Minimum ratio .105; maximum face area expansion 42.48 times.
  Triangle 372's area changes from 1,407 (material) and 1,409 (pre)
  to 46,960 mm², with edge ratios 6.70/4.98/5.48. Its adjacent hinge
  changes 3.39/3.89 degrees to 140.57 degrees.
- A bounded post-hoc correction permitting 35 mm maximum motion per
  endpoint cannot restore the material: one 481 mm edge is only about
  88 mm in true rest, and moving both endpoints by 35 mm still leaves
  an edge of at least 411 mm (at least 4.68 times its real rest length).
  More global contact-only pushes on the distorted panel cannot solve
  the physical quality gate under that bound.
- The genuine pre-collision pose itself is not a safe dressed result:
  79 vertex, 251 edge-midpoint and 172 center body errors, and 8,084
  old covering-poke samples, maximum signed layer error +.378 m.
  The old solver moves pre vertices by a median 88 mm, p95 486 mm, max
  675 mm. The pre-cloth pattern is a narrow open front panel (a width
  calculation in the old generator is unused); realistic draping may
  require a different explicitly constructed initial material pattern
  and support geometry, not new rest lengths invented from torn output.

## Isolated equilibrium hypothesis

The new experimental solver uses the actual material and pre-pose panel,
pins two upper-left shoulder-side material vertices as a simple declared
support approximation, and preserves at least 95% of the original
shoulder-to-hem drop and the existing floor. This is not a validated
historical clothing construction. True original material edge bounds
are [.92,1.08]. Body vertex/edge-midpoint/center, original covering
contacts, and bilateral edge-length linearizations act on the same
displacement unknowns. A batched Jacobi field proposes each bounded step;
contact representatives per triangle reduce solve cost, but **every**
original inner sample and all body samples are remeasured on each
candidate. No touching layer is hidden, no triangles are deleted and
there is no last collision-only overwrite.

Steps have a fixed 20 mm trust radius, a maximum 0.25 m displacement
from genuine pre-pose, and 16 sweeps. This is a new initialization
experiment, separate from the prior failed 35 mm post-collision patch.
The output has finite, floor, pin, area, hem and true material gates
in addition to unchanged full sampled pair gates. No moving-picture,
self-contact, continuous body triangle intersection or physical
cloth constitutive claim is made. Subsequent full genuine scene, existing
front raster and conservative original projected mask coverage checks
remain mandatory and are present in the explicit diagnostic.

The three independent algebraic Jacobi probes passed in read-only
Python (intersection (.006,.0045,0), incompatible residual .006, true
edge .112 -> .108; locked support unchanged). The exact local cached
one-pose result **FAILED** after 16 sweeps (136.23 s):
body vertex/edge/center errors 79/251/172 -> 6/21/13, layer pokes
8084 -> 1623 and worst layer error .378 -> .144 m. The hem drop retained
97.236%, pins stayed fixed and floor/triangle area remained valid.
However, the maximum true material ratio increased 1.071 -> 4.120,
minimum .878 -> .775, 432 edges out of band, and the displacement
bound .25 m was reached. The solver returned the unmodified pre-array
byte-identically with an explicit failure. No body/raster/coverage or
production acceptance is claimed. The summed contact merit overwhelms
the hard material goal at intermediate iterates: genuine material
projection/feasible-set initialization (or an independently evidence-based
initial drape pattern with physical excess) is the next research direction;
do not increase displacement/strain gates or use the distorted rest.

The normal test suite, workflow and production callsites are unchanged.
For an explicit real run after the approved pack preparation use
`python -m pytest tests/diagnose_toga_material_equilibrium.py -q -s`.
No actual derived asset is uploaded or included here. Any later route wind
solver must retain deterministic relative velocity/ambient force on the
same time base as physically feasible cloth; this failed isolated
equilibrium is not a reason to adopt PR9 now.
