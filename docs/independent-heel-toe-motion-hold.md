# Independent-source straight heel/toe-marker motion trial: HOLD

2026-12-25. Research parent
`33fe038b4a930b58768b4e75450e7342b61264f1`. A new bounded motion
window on authorized existing source only. No quiet-stance thigh
deformation, skin adjustment, muscle or force approximation,
production change, or whole-gait acceptance.

## Sources and predeclared choice

- Existing licensed HOLD references (CC BY 4.0 source; no uploaded
  or reconstructed source files):
  Take007 SHA256 `a9313b4f054054dfbd2779da404b63ec3ede4b305394521b6cedd1a059043df4`;
  Take004 SHA256 `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
  Source revision `f80b04d384d4ec8922c88deada878c88597a3cf9`;
  existing marker sensitivity ensemble uses both stated floor
  alternatives, three relative heights and two speeds (12 cases),
  estimated markers only. No ground reaction force or source
  marker physical pressure/contact calibration. Existing source
  geometric forward criteria and selection ranking unchanged.
- Ren et al. (2010),
  [DOI 10.1016/j.jbiomech.2009.09.027](https://doi.org/10.1016/j.jbiomech.2009.09.027),
  [NLM](https://pubmed.ncbi.nlm.nih.gov/19878951/).
  In twelve healthy subjects a measured rollover-rocker model had
  roughly 10% ankle and 15% CoP relative RMS error across most
  of stance, with poorer representation around heel strike and toe
  off, for which flexible plantar tissue is a significant limitation.
  Thus an accurate point-rocker trace does not establish true support
  or realistic pressure/soft-tissue response.
- Hansen et al. (2004),
  [DOI 10.1016/j.clinbiomech.2003.12.001](https://doi.org/10.1016/j.clinbiomech.2003.12.001),
  [NLM](https://pubmed.ncbi.nlm.nih.gov/15109762/).
  CoP was actually measured relative to foot, ankle-foot and
  knee-ankle-foot segments for 24 adults. Rocker radii did not vary
  significantly with speed in that study. These are effective
  measured CoP shapes, not a rigid GNM sole constraint.
- Takata et al. (2021),
  [DOI 10.1016/j.dib.2021.106990](https://doi.org/10.1016/j.dib.2021.106990),
  [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC8055551/).
  Actual barefoot force-plate pressure distinguished 10 anatomical
  plantar regions (previously visually reviewed Fig. 1;
  the new screenshot attempt was blocked). 21 normal-foot
  participants had mean initial contact ~50.9ms, forefoot contact
  ~30.2ms, flat portion ~304.7ms and forefoot push-off ~285.4ms.
  These population phase durations are not equivalent to this
  BVH estimated-marker run, and we use neither pressure data nor
  durations to invent events. A regional model based on a leaf toe
  and four material proxy bins is not those ten true anatomy zones.

All literature read 2026-12-25. No raw observations or artwork
redistributed.

Before checking target IK, audit Take007 under the existing
forward-window selector and all 12 marker conditions. Seek a
complete same-side heel-then-toe marker chain, each unanimous
run >=0.06 s, the heel beginning before the toe and ending before
the toe ends, <=9 gap ticks (existing bounded unknown-phase
research maximum), total <=128 ticks. Rank windows as before:
chord/arc ratio, median forward rate, earliest start, then original
side and run order. A noneligible source cannot be relabelled.
Take007 yielded no straight/forward geometric windows at all:
3816 samples at .008333s, quiet calibration present; all-12 marker
counts L heel 557/left toe 541/right heel 666/right toe 928,
complete runs 10/5/15/16 outside the required windows. Hence no
straight source pose candidate on 007. Without change of threshold,
use the previously approved Take004 as the one fixed fallback
source. 004 has 43 geometric windows, 3 eligible ordered chains
and 6 eligible complete heel runs, all ranked from source only.
The first preselection is window 3159–3304, right heel 3169–3182,
right toe 3175–3224. No other interval tested.

The measured target interval 3169–3224 is 56 original ticks,
0.458315s. Heel-only ticks 3169–3174 (6), marker overlap
3175–3182 (8), toe-only 3183–3224 (42); no unknown gap on the
right, **all 12-condition votes on the left are zero for every
tick**, hence no left support enforced or inferred. No full gait
cycle or same-day independent-subject validation. These are
kinematic marker phases, not measured heel strike, toe-off or
pressure phases. Some toe-only marker ticks still have positive
source marker toe-minus-heel height. The source right chord
pitch range is −11.102909 to +1.531166 degrees. Heel-only
estimated toe relative to heel is +1.809936 to +3.090195 mm,
toe-only −22.561852 to +0.809330 mm.

Exact constant SE(2) placement on the existing straight route
fixture: source root XZ arc 0.37942268875987434 m, world-placed
0.37942268875987430 m, source root Y/time preserved. This is
a coordinate transform, not time synchronization to the
independent footfall planner or evidence for a curve, stop or
complete route. Source upper body remains neutral in the target.
Root/source rotation, morphology, existing ROM and all
contact/jerk thresholds unchanged.

## Single correction and fixed-world material roll diagnostic

Baseline uses existing direct source ankle orientation mapping.
Candidate imports the exact preceding research `chord_rotation`
from `d59fbc12` (unchanged code, blob
f44e21d97f0c1b300ffc609429b1672bf883e520). Fixed source-geometry
posterior and distal material proxy vertices selected once in
neutral raw geometry, not a lowest-point fitting sequence.
Align the target provisional heel-to-distal chord elevation to
the corresponding measured source estimated heel-toe chord in
each tick, preserving yaw and toe leaf articulation. Full weight
1 applies across this already selected right marker-union
interval, no interpolated contact phase or tunable correction.
Applied right whole-foot pitch is +1.907103 to +3.118464 degrees;
maximum corrected chord reconstruction error 1.804e−16 rad.
No source root/ankle rotation remodification after outcome.

For both mappings use the **same geometric rolling support
contract**: initial immutable station established from first
source mapped ankle plus its first provisional lowest material
vector, on floor; then preserve that material station while
it remains lowest. On an observed material ID change, require
monotonic old/new height difference in the existing declared
small SO(3) interpolation and no third lower point at 17
sub-tick checks. One bisection to common height at the geometric
minimum sets the new station by the old-to-new material vector
difference. Preserve actual station XZ within each phase and
endpoint ankle position at transition. No source frames
added or resampled, no support labels inferred on the left.
Initial and following right stations are derived per mapping;
they are not the same anatomical point or identical station
coordinates between baseline and candidate. No station search
to make a numerical pass. These are geometry-based contact proxies
and the sub-tick proof concerns the provisional rigid/leaf
geometry only. Actual weighted sub-tick pose, loads, and C1
dynamics are not certified by this discrete trial. It cannot be
called a true support transfer even when the point residual is
nanometres.

## Results (baseline versus exactly one chord correction)

Both 56/56 original ticks have rated both legs and pelvis;
all 64-control parent-bone length residual max 2.776e−16 m.
Each actual weighted full mesh evaluated, plus strict
nonadjacent interior segment-triangle crossing pairs over both
leg-category meshes for **all 112 actual poses**. Only that
leg-category strict pair check is performed across all
ticks, not an all-body clearance certificate.

| Metric | Baseline old direct mapping | One measured chord correction |
|---|---:|---:|
| Exclusive heel ticks lowest posterior region | 0/6 | **0/6** |
| Exclusive heel ticks lowest anterior-before-toe region | 6/6 | 6/6 |
| Provisional posterior minimum gap during exclusive heel, mm | 11.256–12.939 | 5.960–7.157 |
| Actual posterior min gap whole window, mm | 11.256–41.689 | 5.960–37.257 |
| Exclusive toe ticks actual lowest distal region | 26/42 | **13/42** |
| Exclusive toe ticks lowest anterior-before-toe | 16/42 | 29/42 |
| Actual distal-region min gap whole window, mm | 0–0.57079 | 0–1.04712 |
| Actual fixed station anchor error max, nm | 88.407 | 91.867 |
| Actual fixed station slip max in multi-tick phases, µm/s | 14.306 | 14.334 |
| Actual right min floor range, nm | −7.346 to +11.280 | −12.003 to +6.624 |
| Actual right max deviation from observed mapped ankle, mm | 7.76852 | **12.94831** |
| Actual right ankle speed peak, m/s | 0.250923 | 0.278809 |
| Actual right ankle accel peak, m/s² | 2.896340 | 3.152520 |
| Actual right ankle jerk peak, m/s³ | 164.076628 | 172.970735 |
| Same source ankle jerk peak, m/s³ | 95.798905 | unchanged |
| Right source-relative ankle jerk limit 1.15 | **1.712719 FAIL** | **1.805561 FAIL** |
| Target right shank heading range, deg | +8.4494 to +32.2792 | +6.8536 to +30.9522 |
| Source right shank heading range, deg | −0.0842 to +18.4058 | unchanged |
| Actual right knee flexion range, deg | 22.9572–26.2236 | 18.1538–22.7829 |
| Actual cross-leg strict skin pairs peak | 36 | 30 |
| Actual cross-leg intersection ticks | 40/56 (3185–3224) | **40/56 (3185–3224)** |
| Finite exact coplanar plantar support area | 0 | **0** |

Both achieve correct mathematical local ankle target residual
<7e−16 m and requested orientation error about 3.2e−6 degrees or
less. Left measured source ankle error remains <=5.1e−16 m,
left jerk ratio ~1 and floor gaps +12.05 to +45.49mm in both
evaluations. This does not classify support or flight. All pelvis
ROM checks passed; target toe leaf has no explicit ROM. Both
foot nonpenetration gates pass the old tolerance, but tiny actual
negative floor residuals are not true mathematical nonpenetration.

Two baseline geometric material exchanges at measured intervals
3198→3199 (.957004) and 3223→3224 (.336253), contact-station advance
13.7884 and 5.49781 mm. Corrected candidate three exchanges
3192→3193 (.462802), 3211→3212 (.361793), 3219→3220 (.152786),
advances 9.39259 / 14.03633 / 5.49967 mm. Geometry common-minimum
position closure at most 1.56e−17m. Actual weighted station
metrics at the original frames are reported for each phase; the
baseline one-tick final phase has unrateable slip (not passed).
Corrected four multi-tick phases pass the old anchor/floor/slip
tests individually. No actual weighted in-between frame check,
no certificate of smooth physical support exchange. All exact
coplanar plantar areas remain zero; candidate maximum optimistic
16µm-band projected sum is 6.7733 mm² (baseline 2.5906 mm²).
These geometric bands are emphatically not real plantar contact
areas or pressures.

The chord alignment reproduces a measured marker relation and
reduces the heel float/shank offset and unphysical flexion
severity, but still **does not make the heel bear the ground**
during the exclusive heel evidence. Later toe minimum timing
gets worse, source-relative jerk increases and remains above
the fixed bound. The strict cross-leg count decreases in peak
only, not in the duration of failure. These numbers document one
candidate, not a new accepted support or actor design.

**HOLD; no merge, no alternative target adjustment, no
soft-tissue correction.** Worst three remaining faults:
(1) posterior support phase is anatomically wrong and finite
plantar contact unavailable; (2) source ankle motion/jerk and delayed
distal support regress after the correction; (3) 40 actual frames
retain strict cross-leg interpenetration. True toe ROM,
3D mass/force, morphology/foot structural compatibility and
whole-person naturalness remain unknown. The prior plain path
planner and earlier failed actual stance/stride experiments are
unchanged.

## Reproduce (authorized local files only)

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_independent_heel_toe.py \
  /path/to/verified/Walk_Random_Take_007.bvh \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_independent_heel_toe.py
```

Official GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, source weights SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
current in-memory verified exporter pack body.bin
18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json 03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13.
One BLAS/OMP thread. Actual current pack construction 6.57 s;
source audit + actual paired 56-tick diagnostics and all 112
leg-category strict mesh checks 111.919 s. Three data-free
geometry tests passed (common-minimum station closure, intermediate
third lower point refusal, nonfinite geometry refusal). A
preflight probe had an index-name collision and was discarded;
the final recorded actual run uses separate joint/material indices.
No raw files, raw pose arrays, derived skin meshes or source
images are published. No fees, new dependencies, or main edits.
