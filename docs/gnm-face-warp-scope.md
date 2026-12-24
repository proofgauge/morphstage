# Protect official facial identity from coordinate-box warps

This experiment restores original GNM facial identity rather than smoothing,
replacing or repainting a face. It follows the earlier body-relief correction
and explicit official pupil/cornea work. Materials, eye source groups,
topology, identity coefficients, expression coefficients, motion, lighting
and body proportion controls are not replaced.

The old exporter applied three abrupt coordinate-based terms: jaw X scale
inside y=1.46–1.54m and z>.02m, forehead/brow Z offset inside
y=1.60–1.66m and z>.06m, and age-related jaw Y translation within the
same jaw box. Even the base export (gender 0) pushed the brow by 3mm.
Because the box is recalculated separately on every identity endpoint,
nearby vertices can fall on opposite sides or enter/exit the box as any
official PCA mode changes. This adds a discontinuity to the original
face, eyelids, eye globe, teeth and tongue. The old portrait's implausible
forehead pits, long eyelid seam and mouth corner shapes have a strong
geometric cause independent of surface reflectance.

GNM Body's official source head group contains 17,821 vertices and shares
the documented head expression basis. Identity shape and eye geometry
are source-coherent: see the fixed official docs at
https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md
and https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_HEAD.md.
We exclude these source IDs from the three hard facial terms in both the
neutral basis and all identity endpoints. The source IDs do not change
when the geometry moves. No new skin vertices, materials or rig data are
invented. Existing anatomy diagnostics still use their source groups.

The historical implementation also accidentally hits some non-head
vertices under height and limb-length morphs. Removing all coordinate
terms would change those two non-head morph endpoints by up to 14.26mm
and 13.17mm. This specific experiment retains their previous behavior
rather than silently changing the body. An independent body-proportion
correction must diagnose those effects separately.

## Actual verified pack numeric evaluation

Fixed official source 69a73d4 with published Body NPZ hash, fixed
face-shape/optics parent, same official raw neutral, same athletic idle
pose and same camera. No new files downloaded or raw data uploaded for
the evaluation. In-memory regeneration of the exact candidate algorithm:
base, **20/20 morphs and 10/10 correctives have zero difference outside
the source head group**, compared to the previous pack. The actual
athletic rest mesh has exactly zero outside-head difference and a
maximum change inside head of 8.429mm. The neutral base restores
8,566 head vertices (maximum 4.066mm). Recomputed normals/anatomy
and three head-local pose correctives are allowed to differ as a
consequence of the restored surface; true expression deltas, source
topology, joints and other asset data remain unchanged.

The actual original forehead, orbital/socket and mouth semantic source
regions were compared to official raw neutral; all metrics use actual
source skin triangles touching the relevant region. Face normals are
relative to the corresponding raw neutral triangle, not a claim that
any expression's normal must stay identical to neutral.

| Athletic rest model region | old edges >2× | fixed | old areas >3× | fixed | old triangle normals rotated >90° | fixed |
|---|---:|---:|---:|---:|---:|---:|
| Forehead/brow | 11 | 0 | 0 | 0 | 1 | 0 |
| Eyes/orbital/socket | 547 | 0 | 320 | 0 | 210 | 0 |
| Mouth/cheeks/chin | 7 | 0 | 7 | 0 | 3 | 0 |

Orbital face-normal rotation p99 fell 152.14°→8.21°; forehead
59.81°→3.42°; mouth 35.54°→5.11°. These are diagnostics on one
verified actor and morph state, not a worldwide human shape claim.
At the fixed portrait 15° yaw, geometric skin-aperture iris visible
pixels L/R 138/133→141/134; sclera 346→349. At 0° and -15° both
true eyes remain similarly exposed. The diagnostic omits the corneal
shell only for depth comparison; actual material optics must be checked
in the renderer.

Acceptance additionally needs an independently regenerated pack with
pinned source and verified hash, actual same-camera front/back portrait
with old/new pose, optics and shading unchanged, whole-pack non-head
comparison, official assets check and full existing CI. The earlier
face-relief and eye-material tests remain active. The existing overly
large face-slider PCA coefficients and incorrect blink direction are
separate defects; do not claim complete facial realism or fix those
by smoothing or deleting the true source mesh.
