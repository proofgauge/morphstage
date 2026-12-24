# CPU free-hem dynamics experiment (not connected to the renderer)

**Isolated curvature candidate; formal CI pending.** The current GNM wardrobe path builds, skins, applies
time-dependent wind and projects cloth anew at each sampled time. It does not
integrate garment velocity or contact history. The real sparse chiton
observation showed frame-local knee corrections and same-time differences
after seeking, not an inertially delayed free hem. A more convincing material
or a phase shift cannot fix that structural limitation.

This branch introduces an independent numeric strip and moving spherical
contact proxy, not a replacement human mesh. It does not change GNM, existing
wardrobe or production animation/collision entry points, scene schemas, CI
workflows or existing quality thresholds. The initial isolated trial was measured in public CI and did not pass its lag gate. Subsequent numeric read-only experiments measured the curvature candidate below; they are not a production garment or formal CI pass.

## Model and references

A shared [experiment specification](../schema/cloth-inertia-prototype.json)
defines a connected 5-by-9 vertex sheet with an open, freely moving lower
edge. Its top row is pinned. The solver keeps positions and velocities,
integrates gravity and damping at fixed integer ticks of 1/120 second,
and projects compliant structural and shear distances plus more compliant
three-point bending-curvature proxies. The separate stretch/bend treatment is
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
Self-contact, full dihedral bending/anisotropic material modeling and cloth-layer
interaction are not implemented.

Python and TypeScript use the same topology, settings, constraint traversal,
time convention and acceptance quantities. A query for an older integer tick
resets and replays from the same neutral sheet; repeated queries do not step
again and return copies. Requested display cadence never changes the
integration step. This deliberately simple replay does not address production
checkpoint performance or the existing pose/plant/wind sampling state.

## Measured failure, causal model correction and retained gates

The original coefficient set (two-hop chord distances, bending compliance
0.00025) was run in
[PR #7, Studio CI 51603771021](https://github.com/proofgauge/morphstage/actions/runs/51603771021)
with the original fixed contact pulses. It failed the unchanged 2–18-tick lag
gate (25/22); the other metric values, including nonpenetration, were within
their bounds. The first tuning candidate changed bending compliance to
0.00010 while retaining the same two-hop model. Actual Python 3.12.16/NumPy
2.3.5 read-only numeric checks on the exact saved solver and JSON agreed with
TypeScript; this made the lag 27/22, not better.

Read-only exploratory calculations using Node 24's built-in TypeScript
transform and a separate JSON module reproduced the original Studio values.
Changing only damping from 3.5/s to 7 or 10/s reduced response amplitude and
tail but not the 48-tick lag (25/21 for both pulses). Correcting uniform
per-vertex mass to relative lumped triangle area did not improve the lag
(28/24 at original damping; 28/25 and 29/25 at the two higher damping
coefficients). Those experiments are not adopted.

The straight uniform strip's two-hop **chord length** responds quadratically
to small transverse middle-vertex deflection. Replace only that proxy with
a three-point curvature norm

`C = ||x_i - 2 x_m + x_j|| - ||r_i - 2 r_m + r_j||`.

For the original equally spaced flat rest rows, the second term is zero up
to floating-point round-off. Along the normalized second-difference direction,
the gradients of the first term are `(n, -2n, n)`: translation invariant,
rotation invariant, and first-order in a small bend. The XPBD denominator is
`w_i + 4 w_m + w_j + compliance/dt²`; the corresponding displacements
preserve the pin inverse-mass convention. The structural/shear constraints,
masses, damping, contact response, traversal, pulses, topology, fixture and
all acceptance thresholds are unchanged. This is still a regular-lattice
curvature proxy, not a calibrated textile or a general curved-rest hinge.

Measured TypeScript numeric trials (not Vitest/typecheck):

| Curvature proxy compliance | 48/72 tick peak lag | 48/72 tick max stretch |
| ---: | ---: | ---: |
| .001 | 25 / 21 | 1.03328 / 1.02521 |
| .0005 | 24 / 20 | 1.03017 / 1.02154 |
| .00025 | 21 / 17 | 1.02508 / 1.01663 |
| .00015 | 18 / 14 | 1.02043 / 1.01316 |
| .00010 | 16 / 11 | 1.01759 / 1.01117 |

Retain .00010: it is the previously chosen hypothesis coefficient, now used
in the corrected physical proxy, with a margin inside the unchanged target.
Both pulses gave zero sampled triangle min gap, pin/precontact difference
zero, peak hem response 0.15637/0.13343m, and final/peak magnitude
0.0980/0.0808. All other existing numeric gates passed in that exploration.
No lag result was forced by directly moving the hem.

Python mirrors the same constraint equations and ordering. The focused
existing Python/Studio tests and byte-identical seek/replay gate remain
mandatory on this exact code. The actual GNM integration, self-collision,
material calibration, visual quality, real-body motion and runtime budget
are still open. Do not adopt a failed gate or extrapolate the synthetic
pulse lag to an actual chiton.
 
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
