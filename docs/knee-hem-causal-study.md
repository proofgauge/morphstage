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

## Actual scope, result and causal separation

All production-profile sequences use 25 ordered samples over one second at
24 fps, carrying the real wind/plant state. Distinct clothing and shapes
are not pooled. Reported gaps/crossings are local knee-skin-to-lower-cloth
triangle pairs, not a global body clearance certificate.

| Actual state | Frames with strict crossings | Frames with <8 mm pairs |
|---|---:|---:|
| Athletic Greek chiton, authored .88 | 4/25 | 13/25 |
| Tall-feminine Greek chiton, authored .88 | 7/25 | 8/25 |
| Athletic Greek chiton, existing .50 length control | 0/25 | 5/25 |
| Athletic Roman tunica, authored .70 | 0/25 | 22/25 |
| Athletic Greek chiton, authored .88, **zero actual force diagnostic** | 7/25 | 9/25 |

The .50 setting is a separate observation of the existing hem-length
control, not the proposed fix or a recommendation to shorten the
original garment. At athletic frame 0 the .88 chiton's actual left
knee clearance improves 3.95670→8.49445 mm in the same frame, i.e.
genuine contact correction is present. At frame 2 the right knee still
has 63 strict crossing pairs; the unchanged independent
`strict_crossing_pairs` oracle reproduces all pair identities. Across
25 frames the total counts for athletic and tall-feminine longer
chiton are 241 and 385 crossing-pair occurrences (not unique injuries
or real-world measurements).

### Apparent lag is not a cloth dynamics measurement

In the same local pelvic frame, compare fixed knee and lower cloth
material marker series over candidate lags -6..+6 samples. Positive
lag means the hem follows the knee. Pearson correlation maximizes on
the overlap of each shift; the full curve and match count remain in
the QA record. The Roman tunica has a high position correlation and
peak at +1 frame, but it is almost identical *before and after* the
collision, e.g. athletic left .9857→.9856, right .9824→.9821.
The velocity series peaks at zero lag. This is consistent with
skin/pose-driven hem movement, not proof of contact-driven material
inertia or a valid 41.7-ms target. For the longer chiton, the left
position peak is at the negative boundary (-6, r=.4240), right +4
(r=.3685); neither is a stable bilateral delay. On the same left
side collision correction changes sagittal hem average by at most
4.414 mm, while the overall hem moves by 50.885 mm.

The existing engine has no previous-cloth position or velocity in
its garment solve. It *does* generate apparent wind equal to
-0.35 times recent root velocity even when external wind, gust and
turbulence are zero. In the unaltered path the ordered sample vs a
fresh seek at 2/24 and 6/24 differ by up to 23.6572 and 58.0358 mm
respectively on lower cloth (hip-relative). This is not necessarily cloth
history. With the diagnostic force ablation, those same comparisons
differ by just .000640 and .001274 mm, and pre-collision differences
are at most .000017 mm. That is strong evidence the current
path-dependent signal is not physical contact inertia. The new
trial below therefore keeps actual collision correction and does not
alter either normal or controlled airflow.

The complete 25-frame true-zero-force control independently leaves 395
strict crossing occurrences in 7 frames. The knee anterior-marker excursion
is 317.766/318.472 mm left/right, but the hem sagittal excursion is only
5.406/4.473 mm (versus 50.885/46.464 mm with the relative velocity term).
A cross-correlation still yields +4/+3 sample peaks (r=.851/.433).
Since the same force-free evaluator is independent of prior cloth pose
at the seek witnesses, this apparent lag is a pose/contact-geometry
relationship, not evidence of memory. The 8-mm engineering gate also
fails in nine force-free frames. The previous failure cannot be fixed
by a small lag or by removing the airflow.

The next valid experiment should distinguish a real knee intervention
from an independently moving pose by controlling identical initial
cloth/body state, same subsequent trajectory, and local surface
contact and strain, following the separately documented [causality
protocol](https://github.com/proofgauge/morphstage/blob/3c660e247cf88d833e3173302f32b939433a2bdc/docs/hem-causality-and-outline-validation-20261225.md).
A measured time constant would require actual synchronized cloth
and knee reference motion, rather than inventing one from an animation.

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
python tools/verify_knee_hem_diagnostics.py --mode scope
python tools/verify_knee_hem_diagnostics.py --mode history
python tools/summarize_knee_hem.py local-diagnostics.jsonl
```

For the lower-only measurement, add `--isolated-exact-rank`. With SciPy
already installed locally only, add `--accelerated-nearest` (optional
`--oracle-every 191`). Do not install it as a new project dependency.
