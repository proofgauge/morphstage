# Toga true-material developable panel — NO-GO (2026-12-25)

This is the follow-up to the [two-pose envelope NO-GO](toga-material-pattern-20261225.md), not a successful drape. The experiment corrects the earlier **material metric** defect by creating one fixed planar pattern and a genuinely length-preserving analytic embedding, then tests the resulting single-shoulder initialization on the exact actual kneel pair. It fails physical contact, retained coverage and visual size. Do not adopt the cone, fold, pattern, new topology, or any threshold change.

## Independent fixed geometry and actual support

Use the same exact `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f` lab fixture and `aa1218325eb1c05238a179a6815c26964f8a5255` PR9 wind. The local-only cache verification covers the six fixed source blobs, the official weight checksum, fixed wind blob, array descriptors, and actual reproduced body/normals/spine/wind/topology. No actual body, garment, cache, photo, or derived array is exported or stored.

The genuine left/right arm-root midpoint and actual knee midpoint determine a downward axis tilted 9.746° from vertical. Find an actual upward-facing skin sample in the left shoulder/arm-root neighborhood from genuine source weights (summed influence ≥.5). The chosen point is 136.4 mm from the true left arm root; normal Y=.600. Offset by existing 8 mm body margin along its unit actual normal. **One vertex** at the upper cut equals this point; no full ring or hidden extra pins. The nearest inner sample is 87.99 mm away. This support is a geometric pin for the reference experiment, not anatomically validated fabric retention. Contact over the rest of the cloth must be proved separately.

An open 201.6° angular sweep with a 141 mm diagonal upper cut hangs away from the supported left shoulder. The hem plane uses the old genuine minimum Y. For each real core/upper-arm/leg or tunica (vertices and triangle centres) point beneath the cut and at least 20 mm down its axis from support, find the required linear radius slope with original body/layer margins plus fixed 6 mm mesh-chord design allowance. The 20 mm cutoff applies only to the slope design; **the old full body and layer gates later inspect all actual source samples with unmodified tolerances**. Use one global slope, not per-row or per-frame scaling. This fit sets k=.93737 over 12,204 relevant samples, producing nominal hem radius 1.505–1.883 m.

The reason for the giant cone is localized at the supported shoulder: one real body point only 23.888 mm down the axis needs 22.392 mm more radius, driving the global slope. Beyond axial drop .25 m, the corresponding maximum required slope is just .12929. A global straight ruled cross-section is also insufficient under the conservative whole-height envelope: among 461 upward-facing actual shoulder-region samples, best support gap is 49.20 mm, no point within .8 mm. These are **conditional geometric bounds for the tested cone/ruled choices**, not a proof that a more general folded cloth geometry is impossible.

## True material and folded embedding

Let alpha=atan(k), v be the distance down the tilted axis, apex v0 minus r0/k. For an open cone, slant length l=(v-v_apex)/cos(alpha), radius=l sin(alpha). The **planar** pattern uses coordinates (l cos(phi), l sin(phi)) with phi=theta sin(alpha), and the three-dimensional embedding uses radius r at the corresponding axis location and theta. Infinitesimal metric is dl²+l²dphi² in both. The independent rest metrics are measured from the sampled **flat** material mesh, never from the 3-D target. Chord discretization introduces a finite difference that is measured explicitly.

The 25×33 vertex grid has 825 vertices, 1536 triangles and 2360 undirected edges. The left return's first two columns are rotated 30° rigidly about the straight radial generator at column 2; one shoulder vertex sits on that generator. This is a genuine fold without stretch (not a proven hanging U-fold, and the generator is not pinned along its length). Every triangle lies on one side or touches its shared hinge. It shows how an amount of material can be folded without defining a new rest at each pose. It does not solve equilibrium, gravity, thickness, self collision, material hysteresis, or history.

| Material and support check | Actual result |
|---|---:|
| Flat pattern area | 7.53609 m² |
| Flat top / hem arc | 1.20839 / 6.22913 m |
| Material column length range | 1.60358–2.27073 m |
| True edge ratio min–max (float64) | .99973185–1.00000000 |
| True edge ratio min–max (actual float32 contact mesh) | .99973162–1.00000120 |
| Edge count outside [.92,1.08] | 0 |
| Fold edge-length change | <1e-9 mm |
| Shoulder anchor position error | <1e-9 mm |
| Minimum / maximum hem Y after fold | 13.219 / 139.483 mm |

Large absolute area is not automatically valid toga material. The scalar design is not a measured ancient toga pattern. The Getty and Met references in the previous diagnostic support the visual idea of broad, asymmetric hanging material, not the invented dimensions.

## Full actual pair gate — FAIL

Body sampling uses the exact cached posed skin and collision normals. Candidate topology is different, but the original ordered tunica vertex+triangle-centre samples and baseline target remain untouched. Body vertices, all candidate edge midpoints, and triangle centres are checked. The same `_covering_contacts` nearest-face and original >.5 mm poke threshold are used against the entire pair. Old coverage and old 176×200 silhouette overlap are measured separately, with old/new correct triangle topology. No external raster output.

| Gate | Old cache | New analytic initialization |
|---|---:|---:|
| Covered original inner samples | 14,469 | 5,328 |
| Pokes | 11 | 0 |
| Old covered-source retention | — | **36.8236% (FAIL, below 95%)** |
| Body vertex / midpoint / centre penetrations | prior cached body vertex+centre pass | **2 / 3 / 1 (FAIL)** |
| Worst sampled body penetration | — | −14.90 / −13.07 / −10.18 mm |

A zero poke count is meaningless when almost two-thirds of previously covered inner samples are abandoned. The large cone retains 100% of each old raster silhouette (front, side, −35°), but area grows to approximately 2.818×, 2.648× and 2.572×; it is an oversized tent and not a visually retained garment. Some raster points may leave the fixed view, so this is a bounded camera diagnostic. Full cloth-view realism is not demonstrated. Do not replace silhouette preservation with overlap alone, change reach, or exclude failed samples.

## Decision

**NO-GO.** These exact length metrics show a physically meaningful flat cloth pattern can be retained under an open developable embedding and rigid fold, independently of contact corrections. They do **not** demonstrate a safe drape. A broadly flared single cone cannot handle the local shoulder bulge without losing contact over the rest of the garment. The failed global ruled support check reaches the same geometric limitation in another form. Discontinue local radius/penalty tuning. A next useful approach must localize excess material in real folds with a true fixed material metric, under body + inner garment collision and gravity from actual support, rather than moving the entire lower cloth outwards. Full movement, wind, self-contact, numerical equilibrium, and production Studio/Blender parity are not tested.

Only the diagnostic source and scalars are recorded. The official assets and local derived cache stay local, never uploaded or committed; absence cannot be bypassed with synthetic substitutes.

```sh
# In the authorized exact lab checkout, with pre-existing local cache:
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python tools/diagnose_toga_developable_panel.py /local/private/cache.npz
```
