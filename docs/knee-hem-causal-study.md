# Knee-to-hem causal response investigation (HOLD)

Separate diagnostics based on the continuously cut sport hem branch.
No character, production wardrobe, physics, gait, wind, workflow or dependency
changes. The sport garment results are not retracted.

The production Greek chiton lower is one annulus (40 columns × 13 rows)
with waist/spine support, existing linen, existing .88 hem length, zero **external** wind/gust/turbulence. The
existing body-velocity relative-air term is still active during normal
sequence playback. A separate strictly force-free diagnostic ablates
only this term, explicitly; no production change.
Roman tunica is a separate skin-derived shell with separate leg openings:
similar motion across those shells is not evidence of skirt dynamics.
Use the existing `youtube_safe` wardrobe mode and the actual verified
morph-aware pack. The gait itself is a known unresolved dependency.

The measurement defines the neutral knee band from actual source faces:
all skin triangles whose mean height is within 65 mm of the left/right
bind knee, on the corresponding side; there are 696/700 triangles.
Anterior normal-selected source points supply a fixed patella-region
motion marker. The fixed garment chart supplies front sectors of each
leg at knee height and hem height. In the chiton they are rows of the
original pattern, not re-selected moving maxima. All positions/velocities
are in the rotating/translated hip-local sagittal coordinate system.

Closest actual triangle geometry is measured both before and after the
original collision pass; both vertex/triangle directions and nine
edge-edge pairs are evaluated, plus strict interior segment/face crossing.
This is not merely knee-joint or point-cloud distance. The threshold
remains the existing 8 mm with 0.01 mm numerical tolerance.
Time lag in a correlated periodic gait alone is not contact causality:
record incoming and resolved separately and test ordered vs fresh seek.

The computation offers an isolated diagnostic path because the lower
chiton and the upper chiton share rank 2, and lower-rank footwear is
excluded from covering interactions. It invokes the **same** existing
solver on the exact corresponding body and lower layer in each pose.
This path is not a full outfit/contact certificate. Optional diagnostic
SciPy KD nearest accelerates the unchanged scalar nearest-neighbour
oracle; exact ties fall back to the old grid. It is not a production
dependency or a proposed runtime solver. The normal default still uses
the grid. Full-vs-isolated checks on the actual athletic and tall-feminine bodies
at 0 and 2/24 s compare every lower point byte-exact, using the same
solver. The optional nearest implementation matched 15,503 deterministic
queries of the existing grid in those complete outfit and isolated passes
(2,961,066 total nearest lookups). Further, one full **unaccelerated**
actual athletic frame at 0 s took 372.57 s through collision; all knee,
hem and edge metrics exactly match the accelerated isolated measurement.
No claim that this speed is a renderer or full simulator benchmark.

## Single rejected trial

The only trial holds *one preceding sampled frame* of an actual knee
contact-driven outward correction on the contacted material faces,
only where the current fitted response is less. No new cloth modulus,
wind, gravity, strength setting, or body movement. It cannot exert force
before actual knee contact. Full current garment collision remains in
place; changes are evaluated after that pass. At athletic frame 1:
four rows change, largest 4.46949 mm; local body-distance deficits
49→25, zero new body/upper/other tested crossings or deficits, zero
reversed faces. But p95 absolute log edge strain increases
0.012014986→0.012220349 (existing 1e-5 no-regression tolerance).
The displayed hem does not move: 0 mm mean / perimeter difference.
**Rejected.** No extension to other body shapes, no new dynamical
coefficient, no render/adoption of this failed trial.

In the same trial with actual force forced to zero only for diagnosis,
frame 1 fails even more strongly: five changed rows, largest 33.59884 mm;
13 introduced body distance deficits, 20 introduced strict body-crossing
pairs, two introduced self crossing pairs, p95 and max log strain both
increase. The hem still does not respond (0 mm). The trial is rejected
in both conditions independently, not an invitation to tune airflow or
reduce the thresholds.

## References examined, 2026-12-25 JST

Bhat et al. [Estimating Cloth Simulation Parameters from Video](https://publications.ri.cmu.edu/estimating-cloth-simulation-parameters-from-video):
parameters are determined from controlled real-cloth observations and
validated on new motions; no numerical values from another material
copied here. [Archaeological Textiles Review 66: motion capture of a
dancer's gathered skirt](https://tidsskrift.dk/atr/article/download/166430/207532#page=6)
describes optical markers and walking/turning, including leg lifting.
The text was viewed; its image screenshot was unavailable. It supports
the use of fixed garment markers instead of re-picking silhouette
extrema, not invented measurements. [CAPE actual registered motion
examples](https://cape.is.tuebingen.mpg.de/dataset.html) include localized
asymmetric drape under movement; the actual public example montage
was inspected; no restricted dataset or texture acquired.

```sh
python tools/diagnose_knee_hem.py --frames 25 --fps 24
python tools/diagnose_knee_hem.py --shape tall_feminine --frames 25 --fps 24
python tools/diagnose_knee_hem.py --outfit roman_tunica --frames 25 --fps 24
python tools/diagnose_knee_hem.py --hem-length .5 --frames 25 --fps 24
python tools/diagnose_knee_hem.py --force-free --frames 25 --fps 24
python tools/probe_knee_contact_carry.py  # intentional NO-GO
python tools/probe_knee_contact_carry.py --force-free  # same trial, intentional NO-GO
```

For the lower-only measurement, add `--isolated-exact-rank`. With SciPy
already installed locally only, add `--accelerated-nearest` (optional
`--oracle-every 191`). Do not install it as a new project dependency.
