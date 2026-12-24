# Conservative exact radial cornea queries

This is a preview/experimental-solver building block. It is **not** a
new production blink correction, and introduces no mesh, source asset,
model, external dependency, material or animation change.

For a source shell triangle viewed from an interior center, a ray
hitting that triangle has a direction in the normalized positive
cone of its vertex vectors. If the normalized vertex directions lie
in a positive spherical cap, every positive normalized combination
lies in that cap: its scalar projection onto the cap axis is at least
the minimum vertex scalar projection. A small conservative per-face
padding covers Möller-Trumbore's barycentric numerical tolerance.
Caps which cannot be safely bounded in a positive hemisphere
(center-touching, ill-conditioned or wide faces) are unbounded.
Candidates are intersected using the actual triangles and the same
Möller-Trumbore arithmetic as the dense reference; no sphere
approximation, texture, altered globe or discarded real intersection.
A missing hit falls back to all triangles. Radii are returned in
source geometry units, normalized direction lengths, with infinity
for a genuine no-hit ray.

The Python and TypeScript helpers have the same contract and tests:
analytic closed octahedron, edge/corner directions, non-unit rays,
unbounded caps, no-hit dense fallback and invalid directions. The
experimental Python shell diagnostic can opt into `--dense-rays`
reference mode or `--verify-rays` explicit full dense comparison.
The actual production Studio and Blender pose/runtime engines are
unchanged.

## Actual CPU results

Verified local official GNM Body 4.0 source, actual 768-triangle
left cornea exterior on the face-calibrated runtime pack. Fixed
4096 deterministic integer-direction rays, normalized on entry:

| Implementation | Dense candidate pairs | Indexed candidates | Dense time | Indexed time | Max indexed vs dense |
|---|---:|---:|---:|---:|---:|
| Python NumPy | 3,145,728 | 15,755 | .1811s | .0206s | 6.94e-18m |
| TypeScript Node | 3,145,728 | 15,755 | .0862s | .0621s | 0m |

No fallback. First 256 actual ray radii cross-runtime maximum
difference 6.94e-18m. Synthetic analytic and fallback checks passed
directly. These are one actual local CPU's batch wall times, not
guaranteed speed across machines or interactive avatar performance.

The earlier actual tall-actor shell diagnostic evaluated 46,910
queries, 36,026,880 dense ray/triangle combinations versus 177,996
candidate intersections (99.5% reduction), with zero misses;
same-process validation ray time 17.00s→1.927s, max radius discrepancy
5.20e-18m and unchanged tested shape/relative contact/all-view
closure. That prototype motivated this shared robust helper. The saved helper was
then directly tested through the tall actual solver at phases .5 and 1
with explicit dense verification: 32,945 queries, 125,094 cap candidates,
fallback zero, same maximum error 5.20e-18m, matching all sampled
shape/contact/visibility gates. This is still a preview-only algorithm.
The acceleration does not waive any previous eyelid contact,
self-collision, multiple-pose/time, actor-adaptive calibration,
visual or runtime acceptance requirements.

The TypeScript implementation is a bounded testing/engineering
foundation, not a promised real-time animation. Cache actor-specific
shell/key data and measure actual end-to-end runtime before deciding
whether to integrate. Existing blink geometry remains HOLD.
