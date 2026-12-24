# Native scalp triangle contact — **HOLD** experiment

This is an isolated Blender/offline diagnostic and experimental repair, not
connected to `GnmScene`, not a new production gate, and not a reason to enable
native hair. The existing full nearest-vertex normal radius diagnostics in the
rest comb are unchanged. An `accepted` result requires every requested strand,
all of this experiment's contact/shape checks and no failed routes; a prefix
cannot pass. A failed route must not be rendered as an accepted correction.

The actual posed head/skin triangles are queried with Blender's native BVH,
checking near control points (local triangle signed gap), source-triangle
outward departure, straight centreline segment intersections, and three local
radius samples per segment. A root is intentionally attached to its source
triangle; only the first 10 micrometres of the ray and the first two root radii
for radius sampling are the anchoring exception. This is **not** a proof of
continuous finite-radius/smoothed spline, scalp global signed distance,
long-hair/body/cloth collision, self-collision, dynamics or artistic quality.

The fixed-link repair explores bounded candidate directions with four paths
per segment, preserving all seven original link lengths and the actual
barycentric root. It rejects displacement beyond 8 mm, newfound sharp kinks,
remaining contact and prior local radius failures. No unaccepted repair is
wired into the renderer. The current method is too expensive and incomplete
to nominate production acceptance.

## Actual fixed-source diagnostic evidence

Blender 4.3.2; genuine official GNM Body v4 weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
120,000 native strands, first 8,192 source IDs inspected in each actual posed
scene. Values below are raw before this optional repair unless marked V2.

| Real pack / pose / length | failing strands | controls | root departure | root ray | other ray | local radius samples |
|---|---:|---:|---:|---:|---:|---:|
| Old athletic walk t=0, .035m | 39 | 3 | 26 | 31 | 1 | 28 |
| Old athletic walk V2 remainder | 7 | 0 | 7 | 6 | 0 | 2 |
| Old idle t=0, .10m | 146 | 13 | 90 | 97 | 9 | 85 |
| Old idle V2 remainder | 16 | 0 | 13 | 17 | 0 | 2 |
| Official head restoration, athletic .035m | 5 | 0 | 3 | 4 | 0 | 6 |
| Official head restoration, idle .10m | 32 | 0 | 30 | 30 | 2 | 16 |
| Head restoration + five face PCA controls, athletic .035m | 5 | 0 | 3 | 4 | 0 | 6 |
| Head restoration + five face PCA controls, idle .10m | 32 | 0 | 30 | 30 | 2 | 16 |

The old V2 fixed-link corrections preserved roots and count, yielded arc
ratios .9999985–1.0000019 (short) / .9999984–1.0000012 (long), zero new sharp
kink/old radius failures and maximum displacement 7.54 / 7.44 mm. The residual
routes did **not** pass. Expanding the beam from four to sixteen did not
resolve the seven old short-hair failures. Prefix solve + diagnostic took
19.85 / 64.27 s in the actual old geometry run; these are not same-load CPU
performance benchmarks.

The real cause of several old failed routes was folded/inverted head-rest
geometry rather than hair alone. Source face IDs [23626,24287,24288],
[30852,30851,30205], [30205,30208,30852] neutral-to-athletic-rest normal
dot products changed from −.554, −.860, .155 on the old pack to .999956,
.999977, .999980 on the genuine restored-head pack. Rest-to-pose dot products
remained .997–1.000. Dense 1,600-direction tests found some old roots had no
legal first segment within 8 mm; the search did not move or omit roots,
increase the limit or suppress these failures.

The restored-head pack (body.bin SHA-256
`60f3e3f5819db7c8589fdaeeb8ce6d69ede9de216a896ff6dbecea6d274a8073`) and
new face-calibrated pack (body.bin SHA-256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`)
give the same improved raw results shown. The root geometry fix is genuine
independent progress, not an acceptance of full scalp contact. Both updated
packs still have remaining contact in the sampled strands.

Two synthetic tests passed in actual Blender with the experimental source:
fixed-link correction of a plane crossing, and prefix/failed-route acceptance
rejection. These do not replace a real full-strand multi-pose regression. No
raw mesh, source weights, generated assets, workflow changes or extra
dependencies are included in this branch.
