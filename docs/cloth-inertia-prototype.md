# CPU free-hem dynamics experiment (not connected to the renderer)

**Unverified candidate.** The current GNM wardrobe path builds, skins, applies
time-dependent wind and projects cloth anew at each sampled time. It does not
integrate garment velocity or contact history. The real sparse chiton
observation showed frame-local knee corrections and same-time differences
after seeking, not an inertially delayed free hem. A more convincing material
or a phase shift cannot fix that structural limitation.

This branch introduces an independent numeric strip and moving spherical
contact proxy, not a replacement human mesh. It does not change GNM, existing
wardrobe or production animation/collision entry points, scene schemas, CI
workflows or existing quality thresholds. No output image or simulation run
has been verified here.

## Model and references

A shared [experiment specification](../schema/cloth-inertia-prototype.json)
defines a connected 5-by-9 vertex sheet with an open, freely moving lower
edge. Its top row is pinned. The solver keeps positions and velocities,
integrates gravity and damping at fixed integer ticks of 1/120 second,
and projects compliant structural and shear distances plus more compliant
two-hop bending-distance proxies. The separate stretch/bend treatment is
motivated by [Provot (1995)](https://graphicsinterface.org/proceedings/gi1995/gi1995-17/);
the compliant constraints use the XPBD update principle in
[Macklin, Müller and Chentanez (2016)](https://mmacklin.com/xpbd.pdf).
Neither is a calibrated linen constitutive model.

A sphere advances and retreats behind the sheet using two smooth pulse
durations. Only geometric contact moves the sheet in the forward direction:
the hem is not driven by a scripted delay or the sphere's trajectory.
Triangle closest-point barycentric contact corrections are applied to free
corners. A local dissipative velocity adjustment removes inward relative
motion and damps the tangent at corrected points. The importance of
cloth-body and cloth-cloth friction is described by
[Li et al. (2018)](https://doi.org/10.1145/3197517.3201308); this prototype's
approximation is not that solver or exact Coulomb friction. Contact checks
are discrete at fixed substeps, not continuous collision detection.
Self-contact, full bending/anisotropic material modeling and cloth-layer
interaction are not implemented.

Python and TypeScript use the same topology, settings, constraint traversal,
time convention and acceptance quantities. A query for an older integer tick
resets and replays from the same neutral sheet; repeated queries do not step
again and return copies. Requested display cadence never changes the
integration step. This deliberately simple replay does not address production
checkpoint performance or the existing pose/plant/wind sampling state.

## Numerical acceptance before any real garment integration

Run the isolated tests only in an authorized environment:

- `python -m pytest tests/test_cloth_inertia_prototype.py -q -s`
- From `packages/studio`: `npm test -- tests/cloth-inertia-prototype.test.ts`

Each test compares the contact-enabled response with a contact-off control,
for both pulse durations using the same sheet settings. Require a nonzero
contact event, no pre-contact hem difference beyond 0.2 mm, a free-hem peak
response of at least 6 mm, and a peak 2–18 internal ticks later than the
pusher peak (17–150 ms visual design target), rather than delaying contact
itself. Check all triangle-to-sphere gaps at fixed substeps, a maximum
structural/shear edge ratio of 1.08, pinned positions, nondegenerate finite
triangles and a damped final response. The 1.5 mm sampled gap tolerance and
other numeric values are explicit engineering gates for this independent
fixture, not measured textile properties or a change to the current real-body
collision criteria.

At the common tick in 24, 30 and 60 Hz output schedules, and after forward
seek, backward replay and repeated time, each runtime requires identical
position bytes. Compare the reported Python/TypeScript peak/gap/stretch
metrics across runtimes before calling them equivalent. Do not weaken a
failed gate merely to obtain a passing test.

Only after these gates pass should a separate candidate connect persistent
free-cloth state to a body-derived continuous garment with real moving
triangle contacts, deterministic pose/plant/wind sampling, self/other-garment
collision and coverage checks, actual moving visual comparisons, and
CPU/memory measurements. Existing full genuine-GNM regression gates remain
mandatory. No claim of real garment inertia, nonpenetration or FPS-invariant
production playback is made by this isolated prototype.
