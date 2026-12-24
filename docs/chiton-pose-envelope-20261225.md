# Actual pose-aware material envelope diagnostic (local-only preparation)

**Unexecuted preparation.** The
[previous actual hem trial](chiton-hem-equilibrium-20261225.md) retained
the intended hem drop, waist and projected lower silhouette, but failed
material extension/compression and sampled body clearance. It also
confirmed the separate existing upper chiton/belt layer failure.
The repeated full evaluations were expensive. This diagnostic changes
no cloth solver, production code, test threshold, ordinary CI, source
material dimensions or dependency.

## Verify the actual input path, then collect once

Use the exact tested actual GNM fixture from the independent dynamics
branch. At the fixed 0.55s anchor pose, run one actual full evaluator
and one pre-only evaluator from identically reset private plant/wind
state. Compare the actual pre-resolver body, returned body, collision
normals, skin mask, joints, hip/rotation, lower pre/rest/topology and
supported row indices byte-for-byte (dtype/shape and SHA-256). The
full evaluator's post-repair waist positions also must exactly equal
the fast evaluator's pre waist values. A mismatch aborts before any
cache is saved. The pre-only callback then skips downstream garment
repair, not actual pose/morph/skinning/orientation/ground placement.
This is a concrete same-state verification, not a claim that every
possible production state has proven equivalent.

With that anchor equivalence established, collect the predeclared
actual upright walk poses at seconds 0, .27, .36, .55, .65, 98/120,
.95 and 1.08 using the same verified fixture and fresh private state
for each. Those articular samples are independent poses in a
pelvis-relative envelope; they are not a canonical temporal cloth
simulation, seek proof, wind-history comparison or new gait. The
0.55s material rest is the immutable circumference reference for all
poses; no per-pose alteration of that measuring reference.

## Conditional material geometry measurement

For each original lower annulus row, express its actual pre-contact
points and actual body in the corresponding pelvis-local coordinates.
Use the row's median Y plane and record its vertical span. Intersect
actual posed skin triangles with that plane, selecting skin triangles
with at least one lower-joint-weight tagged vertex (the same threshold
used for the lower profile); include mixed boundary triangles and do
not use unrelated arms/hands as skirt support. Store only projected
XZ section intersections and their original source edge IDs. This is
an observed body surface section in the actual motion pose, not a
synthetic body cross-section or an interpolation of keyframes.

For a sole horizontal closed enclosure at a section, the convex hull
perimeter of the actual crossing points is a geometrical lower bound
on that enclosure's circumference. Adding uniform isotropic radial
body clearance r expands the convex hull perimeter by exactly 2πr.
Compare this **conditional planar cleared-hull perimeter** to the
original 3D material row circumference and the unchanged 1.08
maximum extension allowance. Separately compare actual hull support
plus clearance against pre-contact projected ring support in 72
ordered directions. That helps distinguish an insufficient supplied
circumference in the conditional section from an adequately long
but poorly distributed pre pattern. Nonplanarity, changed row
heights, fabric folds, axial strain, collision normal differences and
the waist/layer constraints may all affect actual 3D feasibility.
A conditional deficit does not prove every drape impossible; a
satisfied necessary length bound does not prove a feasible or
nonpenetrating mesh. Sections without enough genuine crossings are
reported as insufficient, never filled by invented geometry.

Record row circumference, pre ring 3D/projected perimeter, required
conditional clearance length, remaining allowance, maximum direction
support deficit, plane span, crossing/hull point count and worst
predeclared pose for each row. The entire actual original material
edge and triangle lengths are also retained locally.

## Root-authorized local-only cache

In a separate exact writable checkout of this isolated branch, reuse
the previously verified official prepared GNM pack and existing
environment. Do not download another asset, install dependencies,
write to the accepted main checkout or bypass a read-only restriction.

First run the numeric geometry/cache checks:

`PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_chiton_pose_envelope_math.py -q`

Then run once with an explicit authorized output directory **outside
the Git repository** (directory must already exist, outputs must not):

`PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_chiton_pose_envelope.py --local-only --out /authorized/local-directory/chiton-pose-envelope-v1.npz`

The script refuses an output inside the repository, a missing explicit
local-only flag, and overwrites. It checks actual official source
manifest digest/counts and full/pre equality before writing. A numeric
NPZ and its JSON sidecar have exclusive output paths; the NPZ is opened
again with `allow_pickle=False` and every numeric array verified by
shape/dtype/content SHA-256. The sidecar records the NPZ file SHA, source
and prepared pack hashes, repository HEAD, pose times, stage comparison
hashes, timings, row reports and conditional limitations. The stdout
line contains scalar summaries and file hashes only.

The cache contains the **generated lower annulus** reference and
pre/local/post geometry at the needed poses, material links/triangle
lengths, waist pin IDs/anchors, plane heights, projected actual lower
section points and original edge source IDs/offsets, and direction
vectors. Complete body mesh, model weights, rest model data, textures,
personal data, hair geometry, rendered people, credentials or raw
prepared binaries are not included. Keep both cache files local;
do not upload them to GitHub, external tools, or public artifacts.
Only necessary aggregate measurements may be reported. Other runs can
read the verified local cache without recomputing the expensive full
actual body capture:

`np.load(local_path, allow_pickle=False)`

The script has not yet run. A mismatch, permission denial, missing
genuine geometry or insufficient section is an observation/blocker,
not grounds to approximate a body or lower a gate. No actual garment
solver or dynamic production acceptance follows from the cache.

