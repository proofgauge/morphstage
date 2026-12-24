# Actual continuous chiton dynamics experiment

**Isolated, unexecuted candidate; no production adoption claim.** The continuous
lower pattern is the actual-GNM shape candidate in `bd97aae`; it does not
repeat the old two-leg shell. PR #7 measured the static shape's contiguous
front profile improving from about 0.214 to 1, with 99.9% previous projected
lower coverage. The independent rectangular strip in the same PR failed its
2–18-tick response-delay gate (25 and 22 ticks). The separate bending-proxy
tuning is unverified. This actual-shape experiment does not treat either
result as proof of natural clothing motion.

## Real input, persistent free cloth, and replay

`tests/diagnose_chiton_dynamics.py` calls the **existing** Python
`evaluate_character` for every integer tick at 120 Hz on a short real official
GNM Body v4.0 walk interval beginning at 0.55 s. It checks the actual model
identity/dimensions; it does not create substitute model weights or body
geometry. Its private test context starts plant and wind state once and
records the actual body, skin collision normals, identified bind-knee
region and post-static-solver waist anchors. No synthetic body input,
interpolated keyframes or output-FPS-dependent pose sampling is introduced.
The actual full evaluator makes this deliberately expensive.

The material constraints are initialized from the actual first lower-chiton
annulus. Its triangle areas determine relative vertex masses. All complete
rows in the existing waist overlap are anchored to the corresponding real
post-collision positions. All other vertices retain **position and velocity**
across fixed timesteps, with gravity, damping, conforming structural/shear
distance constraints and more compliant two-hop bending-distance proxies.
The graph is deterministically colored for disjoint-endpoint numerical
batches. The first pose initializes the cloth; subsequent static free-hem
positions are not given to the integrator. There is no scripted phase shift,
delayed contact, or trailing copy of the rig.

The actual body's nearest-normal surface oracle supplies the unilateral
contact gaps. Vertex, edge-midpoint and triangle-centroid projections are
distributed to the free corners according to inverse relative mass and
sample barycentrics. Surface motion uses the same historical body vertex at
consecutive actual ticks, with a dissipative relative-normal/tangent
adjustment. Existing waist anchors remain immovable, and floor contact is
also unilateral. The fixed constraints use the XPBD distance update idea
[Macklin et al. (2016)](https://mmacklin.com/xpbd.pdf); separation of stretch
and bending treatment is motivated by
[Provot (1995)](https://graphicsinterface.org/proceedings/gi1995/gi1995-17/).
No material coefficient is measured or calibrated linen. The source knee
region is only a documented anatomical-neighborhood classification of the
nearest body sample. The bending coefficient is a hypothesis, not a passed
strip calibration.

These are **discrete sampled nearest-normal** contacts, not mesh triangle
intersection or continuous collision detection, full friction, fabric
anisotropy, true dihedral bending, self-collision, air dynamics, or simulation
of all clothing layers. The retained upper garment, safe folds, belt,
footwear and body are unmodified in the matched diagnostic scene. Production
collision/wardrobe/wind/plant/renderer code, ordinary tests, schemas, Studio,
and workflow are unchanged. The Python-only replay reads the canonical
trajectory after capture; it does not solve the production timeline's
arbitrary sampling, cross-runtime parity, checkpointing, or character
state ownership. The fixed test interval starts its own plant state; no
claims are made about earlier walk history.

## Run real steps only in an authorized prepared environment

After the existing official GNM checksum/manifest preparation:

1. `MORPHSTAGE_CHITON_DYNAMICS_TICKS=1 python -m pytest tests/diagnose_chiton_dynamics.py -q -s`
   measures one real step and the isolated numeric sanity test. It is a geometry
   and runtime smoke test only. The 20-tick option is also smoke only.
2. `python -m pytest tests/diagnose_chiton_dynamics.py -q -s` records the complete
   0.50 s interval (61 real body samples, 60 canonical dynamics steps).
   Keep the full existing regular regression suite separately.
3. Inspect the named compact JSON report and bounded matched PNG. The top image
   row is the current static continuous garment, the bottom the persistent
   dynamic garment, with the same actual poses, full safe layers, side camera,
   2m aperture and pelvis-centered XZ for each column. Failed body/layer/waist or
   silhouette coverage gates prevent generation of a comparison image. The
   knee-contact-ablation control is numerical only and never rendered.

The report records canonical tick contact work-proxy and hem response, body
sampling and solver wall times, retained input array bytes and platform RSS
when available. Start with the one-step measurement; do not claim CPU
performance from code inspection or force a complete long run through an
over-budget environment.

The counterfactual control suppresses only knee-region body projections while
retaining the same other body contacts, gravity, constraints, floor and waist
trajectory. The difference of the free-hem mean forward coordinate in the
actual pelvis frame then measures the modeled response attributable to that
contact intervention, not the motion of a skinned leg or unmeasured textile
force. Require actual knee corrections, at least 6 mm peak response and no
pre-knee difference above 0.2 mm; both contact-projection peak and response
peak must be interior and the latter 2–18 internal ticks later. This repeats
the engineering lag target, but the actual input's projection peak is
**not** a measured knee force or the synthetic sphere's position peak. If the
window contains no distinguishable event, the lag is unidentifiable, not zero
or accepted. Do not relax the threshold or choose a different window after
looking simply to obtain a pass.

Require all actual sampled ticks to retain the existing vertex/triangle
center nonpenetration criteria, plus edge-midpoint checks, finite positions,
no degenerate triangles, exact waist support and active material edge stretch
<= 1.08 (edges wholly inside the imposed anchor are excluded from its active
strain metric, not from collision/coverage). At selected displayed samples
re-run the **existing** all-garment body and layer gates, the new lower
chiton waist overlap gate, and a conservative 95% same-time static lower
projection retention and continuity gate in both front and side views. In
the complete run compare actual solver position bytes at the common tick
under 24/30/60 output requests, backward replay and repeat. Reuse the same
immutable canonical body inputs in each query order: the bytes test does not
certify independent regeneration of a production body trajectory.

Neither a successful isolated test nor a sparse image comparison is proof of
commercial animation or continuous nonpenetration. Require independent real
visual inspection, longer actual motion coverage, self/other-layer contacts,
calibrated material behavior, production CPU/memory measurements, and
equivalent Studio runtime before any production integration. If a gate fails,
retain the candidate and diagnose the cause; do not replace the verified
static shape or weaken existing thresholds.
